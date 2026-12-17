"""Run one release script without provider packages or network access."""
from pathlib import Path
import runpy
import sys
from types import ModuleType


def disabled(*args, **kwargs):
    raise RuntimeError("Inference is disabled for offline analysis")


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        disabled()


def install():
    sys.addaudithook(offline)
    # The archived workflow imports generation-only names even when used for parsing.
    # Refuse calls rather than loading an SDK, a local connector or API credentials.
    for module, names in {
        "rwu_llmconnector": ["get_print_logger"],
        "src.connectors.pdf_connector": ["create_client", "send_text"],
    }.items():
        blocked = ModuleType(module)
        for name in names:
            setattr(blocked, name, disabled)
        sys.modules[module] = blocked


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run Python without -O")
    install()
    sys.argv = sys.argv[1:]
    script = Path(sys.argv[0]).resolve()
    sys.path[:0] = [str(script.parent), str(Path(__file__).resolve().parents[2])]
    runpy.run_path(str(script), run_name="__main__")
