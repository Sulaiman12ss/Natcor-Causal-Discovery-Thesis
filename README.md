# NATCOR Causal Discovery Thesis

This repository contains the reproducibility materials for my Bachelor thesis on causal discovery methods for modal-shift analysis on the NATCOR freight corridor in South Africa.

## Contents

- `01_NATCOR_main_preprocessing_and_discovery.ipynb`  
  Main preprocessing, lag construction, and real-data causal discovery.

- `02_synthetic_benchmark.ipynb`  
  Synthetic benchmark used to compare causal discovery algorithms against a known ground-truth graph.

- `03_NATCOR_robustness_analysis.ipynb`  
  Bootstrap stability, cross-algorithm consensus, temporal robustness, and PCMCI+ alignment.

- `04_NATCOR_causal_effect_estimation.ipynb`  
  Causal effect estimation, robustness checks, and practical effect interpretation.

- `environment.yml`  
  Conda environment file containing the Python version and package versions used for the analysis.

## Data availability

The raw NATCOR dataset is not included in this repository because it may be subject to data-sharing restrictions. The notebooks, generated figures, and environment file are provided for reproducibility of the analysis workflow.

## Reproducibility

The analysis was conducted using Python 3.10.20. To recreate the environment, run:

```bash
conda env create -f environment.yml
conda activate <environment-name>
