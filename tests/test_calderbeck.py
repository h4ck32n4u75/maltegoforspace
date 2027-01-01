"""Calderbeck Satellite Networks: the chain, the graph and the files of the folder."""
import training_case as t


def test_the_chain_the_graph_and_the_files(tmp_path):
    t.chain("calderbeck", "Calderbeck terminal 17 (training)", 15, 4, {"calderbeck, terminal 17, chain.mtgx": 15}, "Login not from management")
    t.graphs_are_what_the_program_makes("calderbeck", tmp_path)
    t.clean("calderbeck")
