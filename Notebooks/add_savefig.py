"""
Adds plt.savefig() before every plt.show() in cells that are missing it.
Run once — idempotent (won't double-add if already present).
"""
import json, re, os

NOTEBOOK = "01_NATCOR_main.ipynb"
SAVE_DIR = "../Figures/Chapter3/EDA"

# Map cell index → output filename (0-based cell index in the notebook)
CELL_FILENAMES = {
    25: "rms_over_time.png",
    26: "rms_moving_average.png",
    27: "rail_vs_road_volume.png",
    28: "operational_reliability.png",
    29: "external_shocks_timeline.png",
    30: "major_external_shocks.png",
    31: "economic_indicators.png",
    32: "freight_demand_indicators.png",
    34: "correlation_heatmap.png",
    35: "variable_distributions.png",
    38: "rms_seasonality.png",
    39: "delay_seasonality.png",
    40: "load_shedding_seasonality.png",
    43: "acf_rms.png",
    44: "pacf_rms.png",
    45: "acf_delay.png",
    46: "pacf_delay.png",
}

with open(NOTEBOOK, "r", encoding="utf-8") as f:
    nb = json.load(f)

cells = nb["cells"]
modified = 0

for cell_idx, filename in CELL_FILENAMES.items():
    if cell_idx >= len(cells):
        print(f"  WARNING: cell index {cell_idx} out of range (notebook has {len(cells)} cells)")
        continue

    cell = cells[cell_idx]
    if cell["cell_type"] != "code":
        print(f"  SKIP cell {cell_idx}: not a code cell")
        continue

    source = cell["source"]
    # Join to string for checking
    src_str = "".join(source)

    # Skip if savefig already present
    if "savefig" in src_str:
        print(f"  SKIP cell {cell_idx}: savefig already present")
        continue

    # Check plt.show() is present
    if "plt.show()" not in src_str:
        print(f"  SKIP cell {cell_idx}: no plt.show() found")
        continue

    # Build the savefig line
    save_path = f"os.path.join('{SAVE_DIR}', '{filename}')"
    savefig_line = f"import os; os.makedirs('{SAVE_DIR}', exist_ok=True); plt.savefig({save_path}, dpi=150, bbox_inches='tight')\n"

    # Insert savefig line before plt.show()
    new_source = []
    for line in source:
        if line.strip() == "plt.show()":
            new_source.append(savefig_line)
        new_source.append(line)

    cells[cell_idx]["source"] = new_source
    modified += 1
    print(f"  ADDED savefig to cell {cell_idx} → {filename}")

nb["cells"] = cells

with open(NOTEBOOK, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=1, ensure_ascii=False)

print(f"\nDone. Modified {modified} cells in {NOTEBOOK}.")
