"""
Fixes savefig paths across all 4 authoritative notebooks so every figure
goes directly into the correct Figures/ subfolder.

Run once from the Notebooks/ directory.
"""
import json, re, os

# ── helpers ────────────────────────────────────────────────────────────────

def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save(nb, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1, ensure_ascii=False)

def cell_src(cell):
    return "".join(cell.get("source", []))

def set_src(cell, lines):
    cell["source"] = lines

def insert_savefig_before_show(source_lines, filepath, makedirs=True):
    """Insert a savefig line before every plt.show() in source_lines."""
    result = []
    added = False
    dir_part = os.path.dirname(filepath)
    makedirs_line = (
        f"import os; os.makedirs('{dir_part}', exist_ok=True)\n"
        if makedirs else ""
    )
    for line in source_lines:
        if line.strip() == "plt.show()":
            if not added:          # only add once per cell
                if makedirs_line:
                    result.append(makedirs_line)
                result.append(
                    f"plt.savefig('{filepath}', dpi=150, bbox_inches='tight')\n"
                )
                added = True
        result.append(line)
    return result

# ── 1. 02_NATCOR_robustness.ipynb ──────────────────────────────────────────

print("=== 02_NATCOR_robustness.ipynb ===")
NB = "02_NATCOR_robustness.ipynb"
nb = load(NB)

ROBUSTNESS_CELLS = {
    14: "../Figures/Chapter4/Consensus/bootstrap_stability_bars.png",
    30: "../Figures/Chapter4/Consensus/temporal_persistence_rms.png",
    36: "../Figures/Chapter4/Consensus/four_pillar_rms_edges.png",
    42: "../Figures/Chapter4/Consensus/four_pillar_all_edges.png",
}

for idx, filepath in ROBUSTNESS_CELLS.items():
    cell = nb["cells"][idx]
    src = cell_src(cell)
    if "savefig" in src:
        print(f"  SKIP cell {idx}: already has savefig")
        continue
    new_lines = insert_savefig_before_show(cell["source"], filepath)
    set_src(cell, new_lines)
    print(f"  ADDED savefig to cell {idx} → {filepath}")

save(nb, NB)
print()

# ── 2. 01_NATCOR_main.ipynb — algorithm graphs (New_Results → Figures) ─────

print("=== 01_NATCOR_main.ipynb — algorithm graph paths ===")
NB = "01_NATCOR_main.ipynb"
nb = load(NB)

# String replacements: old path → new path (applied across all cell source)
PATH_REPLACEMENTS = {
    "New_Results/ges_graph.png":           "../Figures/Chapter4/Algorithms_NATCOR/ges_graph.png",
    "New_Results/directlingam_graph.png":  "../Figures/Chapter4/Algorithms_NATCOR/directlingam_graph.png",
    "New_Results/fci_directed_graph.png":  "../Figures/Chapter4/Algorithms_NATCOR/fci_directed_graph.png",
    "New_Results/fci_pag_graph.png":       "../Figures/Chapter4/Algorithms_NATCOR/fci_pag_graph.png",
    "New_Results/notears_graph.png":       "../Figures/Chapter4/Algorithms_NATCOR/notears_graph.png",
    "New_Results/resit_graph.png":         "../Figures/Chapter4/Algorithms_NATCOR/resit_graph.png",
    "New_Results/kcd_graph.png":           "../Figures/Chapter4/Algorithms_NATCOR/kcd_graph.png",
    "New_Results/causal_algorithm_comparison.png":
        "../Figures/Chapter4/Consensus/causal_algorithm_comparison_natcor.png",
    # eda_missing still goes to EDA folder
    "Results/eda_missing_nb01.png":        "../Figures/Chapter3/EDA/eda_missing_nb01.png",
}

modified = 0
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    src = cell_src(cell)
    new_src = src
    for old, new in PATH_REPLACEMENTS.items():
        if old in new_src:
            new_src = new_src.replace(old, new)
    if new_src != src:
        # Rebuild source as list of lines
        cell["source"] = [l + ("\n" if not l.endswith("\n") else "")
                          for l in new_src.splitlines()]
        # Fix last line (no trailing newline in notebooks)
        if cell["source"]:
            cell["source"][-1] = cell["source"][-1].rstrip("\n")
        modified += 1
        matched = [old for old in PATH_REPLACEMENTS if old in src]
        print(f"  Updated cell: {matched}")

save(nb, NB)
print(f"  Total cells modified: {modified}")
print()

# ── 3. 02_data_preparation_Simulated_dataset_clean.ipynb ───────────────────

print("=== 02_data_preparation_Simulated_dataset_clean.ipynb ===")
NB = "02_data_preparation_Simulated_dataset_clean.ipynb"
nb = load(NB)

SIM_REPLACEMENTS = {
    "Results/causal_algorithm_comparison.png":
        "../Figures/Chapter4/Algorithms_Synthetic/causal_algorithm_comparison_synthetic.png",
    "Results/algorithm_edge_recovery_comparison.png":
        "../Figures/Chapter4/Algorithms_Synthetic/algorithm_edge_recovery_comparison.png",
    "Results/ground_truth_graph.png":
        "../Figures/Chapter3/GroundTruth/ground_truth_graph.png",
    "Results/ges_simulated_named_graph.png":
        "../Figures/Chapter4/Algorithms_Synthetic/ges_simulated_graph.png",
    "Results/fci_simulated_named_graph.png":
        "../Figures/Chapter4/Algorithms_Synthetic/fci_simulated_graph.png",
    "Results/directlingam_simulated_named_graph.png":
        "../Figures/Chapter4/Algorithms_Synthetic/directlingam_simulated_graph.png",
    "Results/notears_simulated_named_graph.png":
        "../Figures/Chapter4/Algorithms_Synthetic/notears_simulated_graph.png",
    "Results/kcd_simulated_named_graph.png":
        "../Figures/Chapter4/Algorithms_Synthetic/kcd_simulated_graph.png",
    "Results/resit_simulated_named_graph.png":
        "../Figures/Chapter4/Algorithms_Synthetic/resit_simulated_graph.png",
    "Results/pc_graph_Simulated.png":
        "../Figures/Chapter4/Algorithms_Synthetic/pc_simulated_graph.png",
    "Results/bayesian_network_graph_Simulated.png":
        "../Figures/Chapter4/Algorithms_Synthetic/bayesian_simulated_graph.png",
}

modified = 0
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    src = cell_src(cell)
    new_src = src
    for old, new in SIM_REPLACEMENTS.items():
        if old in new_src:
            new_src = new_src.replace(old, new)
    if new_src != src:
        cell["source"] = [l + ("\n" if not l.endswith("\n") else "")
                          for l in new_src.splitlines()]
        if cell["source"]:
            cell["source"][-1] = cell["source"][-1].rstrip("\n")
        modified += 1
        matched = [old for old in SIM_REPLACEMENTS if old in src]
        print(f"  Updated cell: {matched}")

save(nb, NB)
print(f"  Total cells modified: {modified}")
print()

print("All notebooks updated. Re-run them to regenerate figures in correct locations.")
