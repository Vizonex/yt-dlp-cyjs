from typing import Any

from cyjs import Context, JSError, Runtime
from yt_dlp.extractor.youtube.jsc.provider import (
    JsChallengeRequest,
    JsChallengeType,
    NChallengeInput,
    SigChallengeInput,
)
from yt_dlp_ejs.yt import solver

try:
    from orjson import dumps, loads
except ImportError:
    # Fallback...
    from json import dumps, loads


def make_challenge(player: str, data: str, is_nsig: bool = False):
    if is_nsig:
        return JsChallengeRequest(JsChallengeType.N, NChallengeInput(player, [data]))
    else:
        return JsChallengeRequest(
            JsChallengeType.SIG, SigChallengeInput(player, [data])
        )

class SolverError(Exception):
    """An unacceptable nono occured when attempting to solve the google puzzle."""


class Solver:
    """Small Javascript solver using CYJS as a backend"""

    __slots__ = ("__weakref__", "core", "ctx", "lib", "runtime")

    def __init__(self):
        self.runtime = Runtime()
        self.ctx = Context(self.runtime)
        self.lib = solver.lib()
        self.core = solver.core()
        # we make the library here so that we can continually solve and defeat google challenages.
        # It allows for repeat wins.
        self.ctx.eval(
            f"""\
        {self.lib}
        function require(name) {{
          const result = (lib?.lib ?? lib)[name];
          if (!result) {{
            throw `Missing library: ${{name}}`;
          }}
          return result;
        }}
        if (typeof structuredClone !== "function") {{
          function structuredClone(x) {{ return JSON.parse(JSON.stringify(x)); }}
        }}
        {self.core}
        globalThis.jsc = jsc;
        """
        )

    def _dumps(self, obj: dict[str, Any]):
        out = dumps(obj)
        if isinstance(out, bytes):
            return b"JSON.stringify(globalThis.jsc.default(" + out + b"))"
        else:
            return f"JSON.stringify(globalThis.jsc.default({out}))"

    def dump(self, obj: dict[str, Any]):
        return self._dumps(obj)

    def loads(self, obj: bytes):
        return loads(obj)

    def solve(
        self, player: str, preprocessed: bool, requests: list[JsChallengeRequest]
    ) -> dict[str, Any]:
        json_requests = [
            {
                "type": request.type.value,
                "challenges": request.input.challenges,
            }
            for request in requests
        ]
        data = (
            {
                "type": "preprocessed",
                "preprocessed_player": player,
                "requests": json_requests,
            }
            if preprocessed
            else {
                "type": "player",
                "player": player,
                "requests": json_requests,
                "output_preprocessed": True,
            }
        )
        try:
            return self.loads(self.ctx.eval(self.dump(data)))
        except JSError as e:
            raise SolverError(str(e))


    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc, tb):
        self.close()

    def close(self):
        self.runtime.run_gc()
