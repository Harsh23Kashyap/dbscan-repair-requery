# Paper selection: Daisy Zhe Wang (University of Florida, CISE)

Checked 2026-12-02. Quick depth: the shortlist is capped at two candidates and the first one that passes the feasibility gate is chosen. The gate asks for: verified authorship, open access, released code installable with pip, public data, a primary experiment that runs on a CPU-only Apple laptop in about 15 minutes per run (30 minutes counting a clean rerun), and a scale at which the reported effect still shows. Candidates are listed in the order they were screened. Substance scores use the weights scientific value 30, centrality 25, headroom 20, scale invariance 15, application and fit 10; they are my judgment from the papers, not external ratings.

## Candidate 1: Simple Rule Injection for ComplEx Embeddings (InjEx)

- Venue and year: arXiv preprint 2308.03269v1, submitted 2023-08-07. The arXiv page shows no journal reference.
- Authors (affiliations from the LaTeX source): Haodi Ma (University of Florida), Anthony Colas (University of Florida), Yuejie Wang (New York University), Ali Sadeghian (University of Florida), Daisy Zhe Wang (University of Florida). Professor's position: 5 of 5 (last author).
- Open access: https://arxiv.org/abs/2308.03269 (arXiv non-exclusive distribution license 1.0).
- Code: none found. The v1 LaTeX source contains no repository link, and a web search on 2026-12-02 for an InjEx repository returned only the paper and unrelated ComplEx code.
- Data: FB15k-237, WN18RR, YAGO3-10, NELL-One and a FB15k-237-Zero split built by the authors. The first four are public benchmarks; licenses were not checked because the candidate failed on code.
- Compute described in the paper: rule mining with AnyBURL, then 100 training epochs per configuration over a grid of 3 learning rates, 2 batch sizes and 7 regularization weights (42 configurations), run on "a shared cluster of NVIDIA A100 GPUs".

Feasibility gate:

| Check | Result |
|---|---|
| Authorship | pass (UF affiliation and author list in the arXiv source) |
| Access | pass (arXiv) |
| Artifact | fail (no released code) |
| Data | pass (public KG benchmarks) |
| Compute fit | fail (reimplementation plus rule mining plus training does not fit 15 minutes per run on a CPU) |
| Scale | not assessed (gate already failed) |

Substance: scientific value 19/30, centrality 20/25 (knowledge-graph reasoning, the lab's stated focus), headroom 13/20, scale invariance 6/15 (the reported gains are on full-size KGs), application and fit 3/10 (no code, GPU grid search). Total 61/100. Not eligible: fails the gate.

## Candidate 2: Learned Accelerator Framework for Angular-Distance-Based High-Dimensional DBSCAN (LAF)

- Venue and year: EDBT 2023 (arXiv comment "Accepted by EDBT 2023"); arXiv 2302.03136v1, submitted 2023-02-06; 7 pages.
- Authors (affiliations from the LaTeX source): Yifan Wang (University of Florida), Daisy Zhe Wang (University of Florida). Professor's position: 2 of 2 (last, senior author).
- Open access: https://arxiv.org/abs/2302.03136 (arXiv non-exclusive distribution license 1.0).
- Code: https://github.com/wyfunique/LAF-DBSCAN at commit 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a (2023-02-26). License: none. The repository has no LICENSE file at that commit and the README states no terms. The original is a Cython extension with C++ headers built by `python setup.py build_ext`; its Python dependencies are numpy and scikit-learn. Because there is no license, the original stays in `private/` and the public reproduction reimplements the mechanism (Algorithms 1 to 3 of the paper) with numpy and scikit-learn, which needs no compiler.
- Data: the repository ships `ds/MS_50k.test.npy` (float32, shape 10,740 by 768; the README calls it "the original testing set of the MS-50k dataset in our paper") and `prediction/MS_50k_eps_0.55_tau_5.output` (float32, shape 10,740 by 2; the README says column 1 holds the cardinality estimator's predicted neighbor counts and column 2 is all zeros). Both are plain .npy arrays with no pickled objects. License: none in the repository; the vectors are passage embeddings derived from MS MARCO, whose terms were not read in this stage. Both files stay in `private/`; public files carry only derived metrics.
- Compute: one exact DBSCAN plus one LAF-DBSCAN pass over 10,740 points in 768 dimensions with eps 0.55 (cosine) and tau 5. On the authors' 28-core workstation the exact DBSCAN took 180.3 s (their Table 4). My conservative estimate for a laptop with scikit-learn is under 15 minutes per full run, to be measured in the execution stage.
- Scale: MS-50k is one of the paper's own evaluated datasets and the shipped file is its exact test split, so nothing is downscaled. The target numbers are Table 5, LAF-DBSCAN on MS-50k at (eps, tau) = (0.55, 5): ARI 0.7581 and AMI 0.7043 against exact DBSCAN, with error factor alpha 1.5 (Table 1). Table 2 also gives exact DBSCAN on MS-50k at (0.55, 5) a noise ratio of 0.65 and 183 clusters, which checks the baseline.
- Out of scope: the paper's speedup claims are wall-clock times on other hardware. The reproduction measures clustering quality and counts range queries, not seconds. The learned estimator (an RMI trained 200 epochs) is not retrained because the training split is not shipped; its released predictions are replayed.

Feasibility gate:

| Check | Result |
|---|---|
| Authorship | pass (both authors at UF per the arXiv source; she is senior author) |
| Access | pass (arXiv) |
| Artifact | pass with limits (released code, no license: private use only, public reimplementation with pip packages) |
| Data | pass with limits (public download in the repository; no stated license, kept private) |
| Compute fit | pass (10,740 points, CPU, numpy and scikit-learn) |
| Scale | pass (the paper's own MS-50k test split) |

Substance: scientific value 17/30 (a short paper with a clear mechanism: skip range queries for points a learned estimator calls non-core, then repair split clusters), centrality 14/25 (a data-management technique, cardinality estimation, from her lab; not the probabilistic knowledge-graph core), headroom 15/20 (alpha is set per dataset by grid search, quality falls to ARI 0.2309 on MS-150k, and estimator error is never separated from algorithm error), scale invariance 13/15, application and fit 8/10. Total 67/100.

## Chosen paper

Chosen paper: Learned Accelerator Framework for Angular-Distance-Based High-Dimensional DBSCAN (Yifan Wang and Daisy Zhe Wang, EDBT 2023, arXiv 2302.03136v1).

Why it won: it is the first of the two candidates to pass every gate check. Candidate 1 has no released code and needs GPU-scale training. LAF ships the exact evaluated test split and the estimator outputs, so its MS-50k quality result (Table 5) can be checked on a CPU in minutes with pip packages. The missing license limits the original code and data to private use, and timing claims are excluded.
