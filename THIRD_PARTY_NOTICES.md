# Third-party notices

## Unslop

The site's design review used the sign list from Unslop by Damir Sokolovsky (skills/unslop/SKILL.md and references/signs.md, commit 620163e), licensed under Creative Commons Attribution 4.0 International (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). No Unslop text is copied into the site; the review in website/UNSLOP_REVIEW.md applies its signs to this site's screenshots.

## LAF-DBSCAN code and data

github.com/wyfunique/LAF-DBSCAN at commit 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a has no license file. Its code was read but not copied, and its MS-50k vectors and estimator predictions are not redistributed. The code in src/ is a separate reimplementation.

## Build tools

The site is built with Vite and TypeScript (both MIT licensed), installed from npm as development dependencies and not shipped in website/dist/.

## Python dependencies

numpy 2.2.6, scipy 1.16.3 and scikit-learn 1.7.2 (BSD 3-Clause) and pytest 9.0.2 (MIT) are installed by uv from PyPI as pinned in environment/uv.lock. None of their code is copied into this project.
