"""Tekeningen van de doorsnede en het krachtsverloop (matplotlib)."""
import matplotlib
from matplotlib.figure import Figure
from matplotlib.path import Path
from matplotlib.patches import PathPatch

KLEUREN = ["#4472C4", "#ED7D31", "#70AD47", "#FFC000", "#5B9BD5", "#A5A5A5", "#9E480E",
           "#264478", "#636363", "#997300"]


def teken_doorsnede(ax, R):
    eig = R["eig"]
    for i, d in enumerate(R["delen"]):
        verts, codes = [], []
        for teken, pts in d.polys:
            p = list(pts) if teken > 0 else list(reversed(pts))
            verts += p + [p[0]]
            codes += [Path.MOVETO] + [Path.LINETO] * (len(p) - 1) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts, codes), facecolor=KLEUREN[i % len(KLEUREN)],
                               edgecolor="black", lw=0.8, alpha=0.85))
        y0, y1, z0, z1 = d.bbox
        ax.annotate(str(d.nr), ((y0 + y1) / 2, (z0 + z1) / 2), ha="center", va="center",
                    fontsize=9, fontweight="bold", color="white",
                    bbox=dict(boxstyle="circle,pad=0.2", fc="black", alpha=0.6))
    b = eig["ymax"] - eig["ymin"]
    ext = 0.15 * max(b, eig["h"])
    ax.axhline(eig["zel"], color="red", ls="--", lw=1)
    ax.text(eig["ymax"] + ext * 0.1, eig["zel"], " e.n.l. z=%.1f" % eig["zel"], color="red",
            va="center", fontsize=8)
    ax.axhline(eig["zpl"], color="green", ls=":", lw=1.2)
    ax.text(eig["ymin"] - ext * 0.1, eig["zpl"], "p.n.l. z=%.1f " % eig["zpl"], color="green",
            va="center", ha="right", fontsize=8)
    ax.set_xlim(eig["ymin"] - ext * 3, eig["ymax"] + ext * 3)
    ax.set_ylim(eig["zmin"] - ext, eig["zmax"] + ext)
    ax.set_aspect("equal")
    ax.set_xlabel("y [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title("Doorsnede  h = %.0f mm, b = %.0f mm, %.1f kg/m" % (
        eig["h"], eig["b"], eig["massa"]), fontsize=10)
    ax.grid(alpha=0.3)


def figuur_doorsnede(R, pad=None):
    fig = Figure(figsize=(6, 5), dpi=110)
    teken_doorsnede(fig.add_subplot(111), R)
    fig.tight_layout()
    if pad:
        fig.savefig(pad)
    return fig


def figuur_krachten(R, pad=None):
    fig = Figure(figsize=(8, 7), dpi=100)
    x = R["rG"]["x"] / 1000
    axs = fig.subplots(3, 1, sharex=True)
    for naam, u in R["uitv"].items():
        axs[0].plot(x, u["M"] / 1e6, label=naam)
        axs[1].plot(x, u["V"] / 1e3, label=naam)
    axs[0].axhline(R["MRd_pos"] / 1e6, color="red", ls="--", lw=0.8, label="Mc,Rd+")
    if R["MEd_neg"] < 0:
        axs[0].axhline(-R["MRd_neg"] / 1e6, color="red", ls=":", lw=0.8, label="Mc,Rd-")
    axs[0].invert_yaxis()
    axs[0].set_ylabel("M_Ed [kNm]")
    axs[1].set_ylabel("V_Ed [kN]")
    w = R["rG"]["w"] + R["rQ"]["w"]
    axs[2].plot(x, w, label="G+Q (kar.)")
    axs[2].plot(x, R["rQ"]["w"], label="Q (kar.)")
    axs[2].invert_yaxis()
    axs[2].set_ylabel("w [mm]")
    axs[2].set_xlabel("x [m]")
    for a in axs:
        a.grid(alpha=0.3)
        a.axhline(0, color="black", lw=0.6)
        a.legend(fontsize=7, loc="best")
        for xs, _ in R["steun"]:
            a.axvline(xs / 1000, color="grey", lw=0.6)
    axs[0].set_title("Krachtsverloop UGT en doorbuiging BGT", fontsize=10)
    fig.tight_layout()
    if pad:
        fig.savefig(pad)
    return fig
