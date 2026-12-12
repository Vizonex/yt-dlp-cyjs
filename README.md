# yt-dlp-cyjs
Another Javascript solver however it is very lightweight and could be used in many different ways.


```python
from pathlib import Path

from yt_dlp_cyjs.solver import Solver, make_challenge


def main():
    with Solver() as s:
        c = make_challenge("74edf1a3", "IlLiA21ny7gqA2m4p37", True)
        data = s.solve(
            Path("test_data/74edf1a3-tv").read_text(),
            preprocessed=False,
            requests=[c],
        )
        with open("data.js", "w", errors="ignore") as w:
            w.write(data["preprocessed_player"])

        with open("data.json", "w") as w:
            import json

            json.dump(data["responses"], w, indent=4)


if __name__ == "__main__":
    main()
```
# Installation
yt-dlp installed with python should allow the plugin to appear. It is a lot smaller
than deno making cyjs a great choice for diskspace needs.
```
pip install yt-dlp-cyjs
```

# Alternatives
There are 2 different solvers that I have made this is one of them.
- [yt-dlp-pyquickjs-ng](https://github.com/Vizonex/yt-dlp-pyquickjs-ng)

