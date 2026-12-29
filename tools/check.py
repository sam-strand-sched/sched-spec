"""Проверка целостности корпуса sched-spec (без внешних зависимостей)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fail(message: str) -> None:
    print(f"ошибка: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    for name in ("spec/rule.schema.json", "spec/op.schema.json"):
        path = ROOT / name
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            fail(f"{name}: {error}")
        if document.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
            fail(f"{name}: ожидается JSON Schema draft 2020-12")

    names: set[str] = set()
    vector_total = 0
    for path in sorted((ROOT / "vectors").glob("*.json")):
        vectors = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(vectors, list) or not vectors:
            fail(f"{path.name}: ожидается непустой список векторов")
        for vector in vectors:
            vector_total += 1
            name = vector.get("name")
            if not name:
                fail(f"{path.name}: вектор без name")
            if name in names:
                fail(f"{path.name}: имя вектора повторяется: {name}")
            names.add(name)
            if vector.get("op") or "request" not in vector or "expect" not in vector:
                fail(f"{path.name} / {name}: нужны request и expect")
            if "op" not in vector["request"]:
                fail(f"{path.name} / {name}: в request нет op")
            expect = vector["expect"]
            if expect.get("ok", True) and "result" not in expect and "error_codes" not in expect:
                fail(f"{path.name} / {name}: expect без result/error_codes")
            if not expect.get("ok", True) and "error" not in expect:
                fail(f"{path.name} / {name}: ok:false без error")

    golden_total = 0
    with (ROOT / "golden" / "cases.jsonl").open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                case = json.loads(line)
            except json.JSONDecodeError as error:
                fail(f"golden/cases.jsonl:{number}: {error}")
            if "request" not in case or "expect" not in case:
                fail(f"golden/cases.jsonl:{number}: нужны request и expect")
            if "op" not in case["request"]:
                fail(f"golden/cases.jsonl:{number}: в request нет op")
            golden_total += 1

    if vector_total < 80:
        fail(f"векторов слишком мало: {vector_total}")
    if golden_total < 1000:
        fail(f"золотых кейсов слишком мало: {golden_total}")
    print(f"ok: векторов {vector_total}, золотых кейсов {golden_total}")


if __name__ == "__main__":
    main()
