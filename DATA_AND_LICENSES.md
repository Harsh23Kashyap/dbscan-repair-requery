# Data and licenses

| Item | Source | License | In the public release |
|---|---|---|---|
| MS-50k test split (MS_50k.test.npy, sha256 f8d31ed9af64925abcf977011237bbd2c152240dee0bf7790bc128fa9f6edf0c) | github.com/wyfunique/LAF-DBSCAN at 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a | none stated | no |
| Estimator predictions (MS_50k_eps_0.55_tau_5.output, sha256 f69307837c1b08f081a9ae89ac74b4ecbd739dbccf3702f2ba7a6a8dee3aaae8) | same repository and commit | none stated | no |
| Upstream code | same repository and commit | none stated | no; read only, not copied |
| Paper PDF and arXiv source (arXiv 2302.03136v1) | arxiv.org | arXiv distribution terms | no; cited only |
| Our code (src/, scripts/, tests/, validate/, website/) | this project | MIT (LICENSE) | yes |
| Aggregate results (results/*.json, results/*/extension.json, baseline.json, progress.jsonl) | this project | MIT (LICENSE) | yes |
| Per-point cluster labels (results/extension/labels.npy) | derived from the unlicensed MS-50k split | none | no, pending a decision |
| Run receipts (results/*/receipt.json.gz) | this project | not applicable | no; they hold local absolute paths |

Python dependencies (numpy, scipy, scikit-learn, pytest) and site build tools (Vite, TypeScript) are installed from their public registries and keep their own licenses; see THIRD_PARTY_NOTICES.md.
