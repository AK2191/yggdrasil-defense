"""Generate embedded UI examples with the real offline CLI contract."""

import base64
import json
import os
import sys
import tempfile
from pathlib import Path

from local_backend_chain import PAPER_PRO_APP_ROOT, run_local_backend_chain


def main(output: Path) -> None:
    os.environ["KI_NOTEBOOK_MODE"] = "mock"
    fixtures = PAPER_PRO_APP_ROOT / "tests" / "fixtures"
    cases = (
        ("below", "public_dot.stroke.rm.b64", "append_below", None, "mock_response_ready"),
        ("side", "public_dot.stroke.rm.b64", "side", None, "mock_response_ready"),
        ("continuation", "public_dot.stroke.rm.b64", "continuation", None, "mock_response_ready"),
        ("empty", "public_text_multiple_lines.rm.b64", "append_below", None, "no_supported_lines"),
        ("failure", "public_dot.stroke.rm.b64", "append_below", "timeout", "simulated_timeout"),
    )
    declarations = []
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        input_path = root / "public.rm"
        for name, fixture, layout, simulate, expected in cases:
            input_path.write_bytes(base64.b64decode((fixtures / fixture).read_bytes()))
            result_path = root / f"{name}.json"
            result = run_local_backend_chain(input_path, result_path, layout=layout, simulate=simulate)
            if result.status != expected:
                raise RuntimeError(f"Unexpected offline demo status for {name}: {result.status}")
            encoded = json.dumps(json.loads(result_path.read_text(encoding="utf-8")), ensure_ascii=True)
            declarations.append(f'inline constexpr char {name}[] = R"rmjson({encoded})rmjson";')
    output.write_text(
        "#pragma once\n\nnamespace remarkable::offline_demo {\n"
        + "\n".join(declarations)
        + "\n}\n",
        encoding="ascii",
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
