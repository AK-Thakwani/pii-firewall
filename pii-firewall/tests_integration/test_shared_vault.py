"""Several firewalls, threads or processes writing to one vault (issue #11)."""
from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from privacy_firewall import InMemoryMappingVault, SQLiteMappingVault, create_firewall

CTX = {"tenant_id": "t", "case_id": "c", "thread_id": "th", "actor_id": "a"}


@pytest.fixture(params=["memory", "sqlite"])
def make_vault(request, tmp_path):
    if request.param == "memory":
        shared = InMemoryMappingVault()
        return lambda: shared
    return lambda: SQLiteMappingVault(str(tmp_path / "vault.db"))


def _send(firewall, text, thread="th"):
    context = {**CTX, "thread_id": thread}
    return firewall.anonymize(text=text, context=context).sanitized_text


def test_two_workers_do_not_overwrite_each_other(make_vault):
    a, b = (create_firewall(language="en", vault=make_vault()) for _ in range(2))
    assert _send(a, "z0@x.com") == _send(b, "z0@x.com")

    ana = _send(a, "ana@x.com")
    bob = _send(b, "bob@x.com")

    assert ana != bob
    for worker in (a, b):
        assert worker.rehydrate(text=f"{ana} {bob}", context=CTX) == "ana@x.com bob@x.com"
    # Within a conversation, both workers use the same token for a value.
    assert _send(b, "ana@x.com") == ana


def test_value_numbered_differently_in_another_thread(make_vault):
    a, b = (create_firewall(language="en", vault=make_vault()) for _ in range(2))
    _send(a, "z0@x.com"), _send(b, "z0@x.com")
    ana = _send(a, "ana@x.com", thread="one")
    _send(b, "bob@x.com", thread="two")

    # Worker b now writes bob's address in the thread where a stored ana's.
    bob = _send(b, "bob@x.com", thread="one")
    assert bob != ana
    context = {**CTX, "thread_id": "one"}
    assert a.rehydrate(text=f"{ana} {bob}", context=context) == "ana@x.com bob@x.com"
    assert _send(b, "bob@x.com", thread="one") == bob


def test_profiles_with_different_scopes_share_a_thread(make_vault):
    vault = make_vault()
    tenant = create_firewall(language="en", vault=vault, token_scope="tenant")
    case = create_firewall(language="en", vault=vault, token_scope="case")
    texts = ["a@x.com", "b@x.com", "c@x.com", "d@x.com"]
    _send(tenant, "other@x.com", thread="other")
    tokens = [_send(fw, text) for fw, text in zip([tenant, case, tenant, case], texts)]
    assert len(set(tokens)) == 4
    assert case.rehydrate(text=" ".join(tokens), context=CTX) == " ".join(texts)


def test_failed_write_does_not_block_the_vault(tmp_path):
    vault = SQLiteMappingVault(str(tmp_path / "vault.db"), busy_timeout=1)
    with pytest.raises(RuntimeError):
        with vault.transaction():
            vault.put("t", "c", "th", "[EMAIL_001]", "ana@x.com")
            raise RuntimeError
    assert vault.get_case_mapping("t", "c", "th") == {}
    vault.put("t", "c", "th", "[EMAIL_001]", "bob@x.com")


def test_concurrent_threads(make_vault):
    workers = [create_firewall(language="en", vault=make_vault()) for _ in range(4)]
    texts = [f"user{i}@x.com" for i in range(40)]
    with ThreadPoolExecutor(8) as pool:
        tokens = list(pool.map(lambda i: _send(workers[i % 4], texts[i]), range(40)))
    assert workers[0].rehydrate(text=" ".join(tokens), context=CTX) == " ".join(texts)


WORKER = """
import sys
from privacy_firewall import SQLiteMappingVault, create_firewall
path, name = sys.argv[1:]
ctx = {"tenant_id": "t", "case_id": "c", "thread_id": "th", "actor_id": "a"}
firewall = create_firewall(language="en", vault=SQLiteMappingVault(path))
firewall.anonymize(text="shared@x.com", context=ctx)
print("ready", flush=True)
sys.stdin.readline()
for i in range(25):
    value = f"{name}{i}@x.com"
    print(value, firewall.anonymize(text=value, context=ctx).sanitized_text)
"""


def test_concurrent_processes(tmp_path):
    path = str(tmp_path / "vault.db")
    processes = [
        subprocess.Popen(
            [sys.executable, "-c", WORKER, path, name],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        )
        for name in ("a", "b", "c", "d")
    ]
    for process in processes:
        assert process.stdout.readline().strip() == "ready"
    for process in processes:
        process.stdin.write("go\n")
        process.stdin.flush()
    outputs = [process.communicate(timeout=60)[0] for process in processes]
    assert all(process.returncode == 0 for process in processes)

    pairs = [line.split() for output in outputs for line in output.splitlines()]
    assert len(pairs) == 100
    mapping = SQLiteMappingVault(path).get_case_mapping("t", "c", "th")
    assert all(mapping[token] == value for value, token in pairs)
