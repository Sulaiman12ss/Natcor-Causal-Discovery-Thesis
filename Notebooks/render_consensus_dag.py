"""
Renders the precision-weighted consensus DAG for the NATCOR thesis.
Output: Figures/Chapter4/Robustness_Results1/consensus_dag_clean.png
         Figures/Chapter4/Robustness_Results1/consensus_dag_clean.pdf

Usage:
    python render_consensus_dag.py

Requirements:
    pip install graphviz
    Graphviz binaries must be installed (brew install graphviz on macOS)
"""

import graphviz
import os

# ── Output path ──────────────────────────────────────────────────────────────
OUT_DIR = "Figures/Chapter4/Robustness_Results1"
OUT_NAME = "consensus_dag_clean"
os.makedirs(OUT_DIR, exist_ok=True)

# ── Colour / style constants ─────────────────────────────────────────────────
GREEN        = "#2E7D32"   # solid, high-stability edges
ORANGE       = "#E07B2C"   # dashed, marginal edges
NODE_FILL    = "#FFFFFF"
NODE_BORDER  = "#333333"
RMS_FILL     = "#FFF9C4"   # highlight the outcome node
FONT         = "Helvetica"
FONT_SIZE    = "11"
EDGE_FONT    = "10"

# ── Edge data ────────────────────────────────────────────────────────────────
# (source, target, weight_label, style)   style: "solid" | "dashed"
EDGES = [
    # Green solid edges
    ("Customer_Trust_Index",      "Durban_Monthly_Rainfall_mm",  "0.40", "solid"),
    ("Wagon_Availability_Ratio",  "Theft_Incidents",              "0.40", "solid"),
    ("Durban_Monthly_Rainfall_mm","Theft_Incidents",              "0.85", "solid"),
    ("Durban_Monthly_Rainfall_mm","RMS",                          "0.85", "solid"),
    ("RMS",                        "Carbon_Intensity_Score",      "0.85", "solid"),
    ("Avg_Delay_Hours",            "Vessel_Wait_Time_Avg_Hrs",    "1.00", "solid"),
    ("Theft_Incidents",            "Vessel_Wait_Time_Avg_Hrs",    "1.85", "solid"),
    ("Loco_Availability_Ratio",    "Vessel_Wait_Time_Avg_Hrs",    "1.00", "solid"),
    ("USD_ZAR_Exchange_Rate",      "Vessel_Wait_Time_Avg_Hrs",    "0.90", "solid"),
    ("Vessel_Wait_Time_Avg_Hrs",   "Diesel_Price_RL",             "1.40", "solid"),
    ("USD_ZAR_Exchange_Rate",      "Diesel_Price_RL",             "1.00", "solid"),
    # Orange dashed edges
    ("Customer_Trust_Index",      "Wagon_Availability_Ratio",     "1.00", "dashed"),
    ("Wagon_Availability_Ratio",  "Vessel_Wait_Time_Avg_Hrs",     "1.85", "dashed"),
    ("GDP_Growth_Proxy",           "USD_ZAR_Exchange_Rate",       "0.90", "dashed"),
    ("Loco_Availability_Ratio",    "USD_ZAR_Exchange_Rate",       "1.00", "dashed"),
    ("Load_Shedding_Hours",        "Vessel_Wait_Time_Avg_Hrs",    "1.40", "dashed"),
    ("Load_Shedding_Hours",        "Maintenance_Spend_Rm",        "1.00", "dashed"),
]

# ── Build graph ──────────────────────────────────────────────────────────────
dot = graphviz.Digraph(
    name="consensus_dag",
    format="png",
    graph_attr={
        "rankdir":  "LR",
        "splines":  "ortho",
        "nodesep":  "0.55",
        "ranksep":  "1.1",
        "bgcolor":  "white",
        "fontname": FONT,
        "pad":      "0.4",
        "dpi":      "300",
    },
    node_attr={
        "shape":    "ellipse",
        "style":    "filled",
        "fillcolor": NODE_FILL,
        "color":    NODE_BORDER,
        "fontname": FONT,
        "fontsize": FONT_SIZE,
        "margin":   "0.18,0.10",
    },
    edge_attr={
        "fontname": FONT,
        "fontsize": EDGE_FONT,
    },
)

# Collect all unique nodes
all_nodes = set()
for src, tgt, _, _ in EDGES:
    all_nodes.add(src)
    all_nodes.add(tgt)

# Add nodes — highlight RMS as the outcome variable
for node in sorted(all_nodes):
    if node == "RMS":
        dot.node(node, fillcolor=RMS_FILL, penwidth="2.0", fontsize="12",
                 label="Rail Market Share\n(RMS)")
    else:
        # Replace underscores with newlines for cleaner labels
        label = node.replace("_", "\n")
        dot.node(node, label=label)

# Add edges
for src, tgt, weight, style in EDGES:
    if style == "solid":
        dot.edge(src, tgt,
                 label=f" {weight}",
                 color=GREEN,
                 penwidth="2.0",
                 arrowsize="0.8",
                 fontcolor=GREEN)
    else:
        dot.edge(src, tgt,
                 label=f" {weight}",
                 color=ORANGE,
                 style="dashed",
                 penwidth="1.5",
                 arrowsize="0.8",
                 fontcolor=ORANGE)

# ── Legend ───────────────────────────────────────────────────────────────────
with dot.subgraph(name="cluster_legend") as legend:
    legend.attr(
        label="Legend",
        style="rounded,filled",
        fillcolor="#F5F5F5",
        color="#AAAAAA",
        fontsize="10",
        fontname=FONT,
        margin="10",
    )
    legend.node("leg_stable",
                label="High-stability edge\n(≥ 3 pillars)",
                shape="plaintext", fontsize="10", fontname=FONT)
    legend.node("leg_marginal",
                label="Marginal edge\n(< 3 pillars)",
                shape="plaintext", fontsize="10", fontname=FONT)
    legend.edge("leg_stable",  "leg_stable",
                style="invis")   # invisible self-loop just to size node
    # Legend arrows
    legend.node("leg_a", label="", shape="point", width="0", style="invis")
    legend.node("leg_b", label="", shape="point", width="0", style="invis")
    legend.node("leg_c", label="", shape="point", width="0", style="invis")
    legend.node("leg_d", label="", shape="point", width="0", style="invis")

# ── Render ───────────────────────────────────────────────────────────────────
output_path = os.path.join(OUT_DIR, OUT_NAME)
dot.render(output_path, cleanup=True)
print(f"Saved PNG : {output_path}.png")

# Also render PDF for LaTeX inclusion
dot.format = "pdf"
dot.render(output_path, cleanup=True)
print(f"Saved PDF : {output_path}.pdf")

print(f"\nTotal edges rendered: {len(EDGES)}  (11 solid, 6 dashed)")
