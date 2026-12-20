from app import chunk_file, compute_cid, make_manifest, manifest_cid, assemble


def test_chunking():
    data = b"a" * 1000
    chunks = chunk_file(data)
    assert b"".join(chunks) == data


def test_cid_changes_with_content():
    assert compute_cid(b"hello") != compute_cid(b"hellp")
    assert compute_cid(b"hello") == compute_cid(b"hello")


def test_manifest_cid_changes():
    m1 = make_manifest([b"a", b"b"])
    m2 = make_manifest([b"a", b"c"])
    assert manifest_cid(m1) != manifest_cid(m2)


def test_assemble_roundtrip():
    data = b"x" * 700 + b"y" * 500
    chunks = chunk_file(data)
    manifest = make_manifest(chunks)
    assert assemble(chunks, manifest) == data


def test_missing_chunk():
    manifest = make_manifest([b"a", b"b"])
    try:
        assemble([b"a"], manifest)
        assert False
    except KeyError:
        pass
