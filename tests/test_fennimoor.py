"""Fennimoor Deep Space: the two chains, the graphs and the files of the folder."""
import training_case as t


def test_the_chains_the_graphs_and_the_files(tmp_path):
    t.chain("fennimoor-deep-space", "Fennimoor Deep Space before the incident (training)", 6, 0, {"fennimoor deep space, start.mtgx": 6})
    t.chain("fennimoor-deep-space", "Fennimoor Deep Space incident (training)", 12, 4, {"fennimoor deep space, result.mtgx": 12}, "Login not from the partner")
    t.graphs_are_what_the_program_makes("fennimoor-deep-space", tmp_path)
    t.clean("fennimoor-deep-space")
