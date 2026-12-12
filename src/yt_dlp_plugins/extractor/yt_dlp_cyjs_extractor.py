import collections
import collections.abc
from importlib.util import find_spec

from yt_dlp.extractor.youtube.jsc.provider import (
    JsChallengeProvider,
    JsChallengeProviderError,
    JsChallengeProviderResponse,
    JsChallengeRequest,
    JsChallengeResponse,
    JsChallengeType,
    NChallengeOutput,
    SigChallengeOutput,
    register_preference,
    register_provider,
)

HAS_CYJS = find_spec("yt_dlp_cyjs") is not None

if HAS_CYJS:
    import yt_dlp_cyjs
else:
    yt_dlp_cyjs = None

@register_provider
class CYJSChallengeProviderJCP(JsChallengeProvider):
    JS_RUNTIME_NAME = "CYJS"
    PROVIDER_VERSION = yt_dlp_cyjs.__version__
    _SUPPORTED_TYPES = [JsChallengeType.N, JsChallengeType.SIG]  # noqa: RUF012
    # If a NONO happens please report it here. 
    # Nonos are always treated as unacceptable results when the solver fails.
    BUG_REPORT_LOCATION = "https://github.com/Vizonex/yt-dlp-cyjs/issues"

    _ENABLE_PREPROCESSED_PLAYER_CACHE = False
    _CACHE_SECTION = False 

    def is_available(self):
        return True

    def _real_bulk_solve(
        self, requests: list[JsChallengeRequest]
    ) -> collections.abc.Iterator[JsChallengeProviderResponse]:
        grouped: dict[str, list[JsChallengeRequest]] = collections.defaultdict(list)
        with yt_dlp_cyjs.Solver() as solver:
            for request in requests:
                grouped[request.input.player_url].append(request)

            for player_url, grouped_requests in grouped.items():
                player = None
                if self._ENABLE_PREPROCESSED_PLAYER_CACHE:
                    player = self.ie.cache.load(
                        self._CACHE_SECTION, f"player:{player_url}"
                    )

                if player:
                    cached = True
                else:
                    cached = False
                    video_id = next(
                        (request.video_id for request in grouped_requests), None
                    )
                    player = self._get_player(video_id, player_url)

                self.logger.info(f"Solving JS challenges using {self.JS_RUNTIME_NAME}")

                # TODO: Benchmark tools. (Probably in the form of a context manager of some kind.)
                self.logger.trace("Running JS Challenge")
                try:
                    output = solver.solve(player, cached, grouped_requests)
                    self.logger.trace("JS Challenge Complete, Google Defeated.")
                except yt_dlp_cyjs.SolverError as error:
                    raise JsChallengeProviderError(f"An Unaccepatble NONO has occured please report it: {error}")                    


                if output["type"] == "error":
                    raise JsChallengeProviderError(output["error"])

                if self._ENABLE_PREPROCESSED_PLAYER_CACHE and (
                    preprocessed := output.get("preprocessed_player")
                ):
                    self.ie.cache.store(
                        self._CACHE_SECTION, f"player:{player_url}", preprocessed
                    )

                for request, response_data in zip(
                    grouped_requests, output["responses"], strict=True
                ):
                    if response_data["type"] == "error":
                        yield JsChallengeProviderResponse(
                            request, None, response_data["error"]
                        )
                    else:
                        yield JsChallengeProviderResponse(
                            request,
                            JsChallengeResponse(
                                request.type,
                                (
                                    NChallengeOutput(response_data["data"])
                                    if request.type is JsChallengeType.N
                                    else SigChallengeOutput(response_data["data"])
                                ),
                            ),
                        )


@register_preference(CYJSChallengeProviderJCP)
def preference(
    provider: JsChallengeProvider, requests: list[JsChallengeRequest]
) -> int:
    return 1200
