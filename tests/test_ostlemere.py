"""Ostlemere Orbital: the chain, the graphs and the files of the folder. The program puts the sent file together."""
import hashlib
import subprocess
import sys

import training_case as t

HERE = t.ALL / "ostlemere-orbital"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    t.chain("ostlemere-orbital", "Ostlemere Orbital firmware update (training)", 30, 4, {"ostlemere orbital, finished chain.mtgx": 30}, "Release file from wrong address")
    t.graphs_are_what_the_program_makes("ostlemere-orbital", tmp_path)
    t.clean("ostlemere-orbital")
    assert {p.name for p in HERE.rglob("*") if p.is_file() and p.suffix in (".img", ".bin", ".elf")} == set()


def test_the_practice_program(tmp_path):
    """The file with the pieces: offset and bytes, as tshark writes them."""
    whole = bytes(range(256)) * 8
    (tmp_path / "pieces.txt").write_text("".join(f"{k}\t{whole[k:k + 1000].hex()}\n" for k in (1000, 0, 2000, 1000)))
    subprocess.run([sys.executable, str(HERE / "practice/rebuild-file.py"), str(tmp_path / "pieces.txt"), str(tmp_path / "out.img")], check=True, timeout=60)
    assert hashlib.sha256((tmp_path / "out.img").read_bytes()).digest() == hashlib.sha256(whole).digest()
