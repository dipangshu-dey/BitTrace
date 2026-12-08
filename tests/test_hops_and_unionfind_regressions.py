"""Regressions: Union-Find recursion crash and hop expansion straying outside the current frontier."""
import random

import pytest

import config
from core import clustering, pipeline
from core.data_fetcher import DataFetcher
from db import database


def _tx(txid, ins, outs):
    return {"txid": txid, "inputs": [{"address": a, "value_btc": 1.0} for a in ins],
            "outputs": [{"address": a, "value_btc": 0.1} for a in outs]}


def test_huge_consolidation_transaction_does_not_recurse():
    inputs = [f"A{i:06d}" for i in range(50_000)]
    groups = clustering.cluster_transactions([_tx("big", inputs, [])])
    assert len(groups) == 1 and len(groups["A000000"]) == 50_000


def test_union_find_depth_compression_and_repeats():
    uf = clustering.UnionFind()
    uf.parent = {i: max(i - 1, 0) for i in range(100_000)}       # worst case: one long chain
    uf.size = {0: 100_000}
    assert uf.find(99_999) == 0
    assert all(uf.parent[i] == 0 for i in range(100_000))        # whole path compressed
    uf = clustering.UnionFind()
    for i in range(10_000):
        for _ in range(3):
            uf.union("hub", f"x{i}")
    assert len(uf.groups()) == 1 and uf.size[uf.find("hub")] == 10_001


def test_union_find_matches_reference_and_ignores_order():
    rng = random.Random(7)
    pairs = [(f"n{rng.randrange(600)}", f"n{rng.randrange(600)}") for _ in range(500)]
    ref = {}
    for a, b in pairs:
        merged = ref.get(a, {a}) | ref.get(b, {b})
        for n in merged:
            ref[n] = merged
    results = []
    for _ in range(3):
        uf = clustering.UnionFind()
        for a, b in pairs:
            uf.union(a, b)
        results.append(uf.groups())
        rng.shuffle(pairs)
    assert results[0] == results[1] == results[2]
    assert {frozenset(v) for v in results[0].values()} == {frozenset(v) for v in ref.values()}


class FakeFetcher:
    """ROOT -> 10 x A -> B -> C -> D, with a cycle back to ROOT."""

    def __init__(self, broken=()):
        root = _tx("r", ["ROOT"], [f"A{i}" for i in range(10)])
        self.history = {"ROOT": [root]}
        for i in range(10):
            ab = _tx(f"ab{i}", [f"A{i}"], [f"B{i}", "ROOT"])          # cycle back to the root
            bc = _tx(f"bc{i}", [f"B{i}"], [f"C{i}", f"A{i}"])
            cd = _tx(f"cd{i}", [f"C{i}"], [f"D{i}"])
            self.history.update({f"A{i}": [root, ab, ab], f"B{i}": [ab, bc], f"C{i}": [bc, cd]})
        self.broken, self.calls, self.last_error = set(broken), [], None

    def get_address_txs(self, addr, max_txs=0):
        self.calls.append(addr)
        self.last_error = "HTTP 429" if addr in self.broken else None
        return [] if self.last_error else self.history.get(addr, [])

    normalize_tx = staticmethod(lambda t: t)


def _expand(fetcher, max_hops):
    txs = {t["txid"]: t for t in fetcher.history["ROOT"]}
    trace = {}
    n = pipeline._expand_hops(fetcher, "ROOT", txs, max_hops, trace)
    return n, txs, trace


@pytest.mark.parametrize("max_hops,expected", [(1, []), (2, ["A"]), (3, ["A", "B"])])
def test_each_round_only_expands_the_current_frontier(max_hops, expected):
    f = FakeFetcher()
    n, txs, trace = _expand(f, max_hops)
    assert f.calls == [f"{level}{i}" for level in expected for i in range(config.HOP_MAX_NEIGHBORS)]
    assert n == 1 + len(f.calls) and len(f.calls) == len(set(f.calls))
    hops = trace["address_hops"]
    assert hops["ROOT"] == 0 and all(hops[f"A{i}"] == 1 for i in range(10))
    assert max(hops.values()) == max_hops
    assert all(hops[a] == {"A": 1, "B": 2, "C": 3}[a[0]] for a in hops if a != "ROOT")
    assert set(trace["tx_hops"]) == set(txs)                       # one hop label per unique txid
    assert all(h <= max_hops for h, _ in trace["tx_hops"].values())


def test_failed_neighbour_is_skipped_and_outage_stops_expansion():
    n, txs, trace = _expand(FakeFetcher(broken={"A0"}), 3)
    assert trace["failed"] == ["A0"] and not trace["stopped_early"] and "ab1" in txs and "ab0" not in txs
    f = FakeFetcher(broken={f"A{i}" for i in range(10)})
    n, txs, trace = _expand(f, 3)
    assert n == 1 and trace["stopped_early"] and len(f.calls) == config.HOP_MAX_CONSECUTIVE_FAILURES


def test_live_pipeline_survives_rate_limit_and_records_hops(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "live.db")
    fake = FakeFetcher(broken={"A2"})
    monkeypatch.setattr(DataFetcher, "get_address_info", lambda self, a: {"chain_stats": {"tx_count": 1}})

    def get_txs(self, addr, max_txs=config.MAX_TX_PER_ADDRESS):
        out = fake.get_address_txs(addr)
        self.last_error = fake.last_error
        return out

    monkeypatch.setattr(DataFetcher, "get_address_txs", get_txs)
    monkeypatch.setattr(DataFetcher, "normalize_tx", staticmethod(lambda t: t))
    result = pipeline.run_investigation("ROOT", max_hops=2)
    assert result["meta"]["hop_failures"] == 1 and result["risk_scores"]
    stored = {t["txid"]: (t["hop"], t["discovered_via"])
              for t in database.get_investigation_transactions(result["investigation_id"])}
    assert stored["r"] == (1, "ROOT") and stored["ab0"] == (2, "A0")
