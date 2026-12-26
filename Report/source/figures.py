#!/usr/bin/env python3
"""figures.py - draws the figures of the report and of the README.

Every value shown is computed by the C library (through trace.c) or read from
Evaluation/results/. Usage, from the project root:

    pip install fonttools uharfbuzz
    python3 Report/source/figures.py            # needs gcc and rsvg-convert

Output: Report/figures/*.svg (README, light and dark) and *.pdf (report).
"""
import csv
import heapq
import math
import os
import random
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw import DARK, LIGHT, Fig, bezier, n, ribbon, taper, text_width  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "Report", "figures")


# ---------- running the library ----------

_exe = None


def trace(nv, directed, source, arcs, delete=None):
    """Load a graph in the C library and return what it stores and computes."""
    global _exe
    if _exe is None:
        _exe = os.path.join(tempfile.mkdtemp(), "trace")
        lib = [os.path.join(ROOT, "Libraries", f + ".c") for f in ("GrapheListe", "GrapheMatrice", "GrapheValueListe")]
        alg = [os.path.join(ROOT, "Algorithms", f + ".c") for f in ("algos_non_values", "algos_values")]
        subprocess.run(["gcc", "-std=c11", "-O1", "-I", os.path.join(ROOT, "Libraries"), *lib, *alg,
                        os.path.join(HERE, "trace.c"), "-o", _exe], check=True)
    text = f"{nv} {int(directed)} {source}\n" + "".join(f"{u} {v} {w}\n" for u, v, w in arcs)
    out = subprocess.run([_exe] + ([str(delete)] if delete is not None else []), input=text, capture_output=True, text=True, check=True).stdout
    r = dict(lists=[], rows=[], dfs=[])
    for line in out.splitlines():
        key, _, val = line.partition(":")
        v = [int(x) for x in val.split()]
        if key.startswith("list"):
            r["lists"].append(list(zip(v[::2], v[1::2])))
        elif key.startswith("row"):
            r["rows"].append(v)
        elif key.startswith("Component"):
            r["dfs"].append(v)
        else:
            r[key] = v if key in ("bfs", "dijkstra", "pred") else bool(v[0])
    return r


# The graph of test_graphe_value_liste() in Algorithms/main.c, arcs in the same order.
G5 = [(0, 1, 10), (0, 2, 3), (2, 1, 1), (1, 3, 2), (2, 3, 8), (3, 4, 7)]
P5 = [(-0.72, 0.03), (-0.07, -0.60), (-0.07, 0.62), (0.50, 0.24), (0.60, -0.48)]


def network(n_vertices=64, w=300, h=236, seed=11):
    """A road-like planar network: well spread points joined by a Gabriel graph.

    Vertices are numbered from left to right. An edge costs its length, or a
    fifth of it on a main road that runs along the bottom and right sides.
    """
    rnd = random.Random(seed)
    pts = []
    while len(pts) < n_vertices:                              # best-candidate sampling
        best = max(((rnd.uniform(0, w), rnd.uniform(0, h)) for _ in range(60)),
                   key=lambda p: min([math.dist(p, q) for q in pts] or [1]))
        pts.append(best)
    pts.sort()
    link = {i: [] for i in range(n_vertices)}
    for i, p in enumerate(pts):
        for j in range(i + 1, n_vertices):
            q = pts[j]
            mid, r = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), math.dist(p, q) / 2
            if all(math.dist(mid, z) >= r for k, z in enumerate(pts) if k not in (i, j)):
                link[i].append(j)
                link[j].append(i)
    near = lambda x, y: min(range(n_vertices), key=lambda i: math.dist(pts[i], (x * w, y * h)))
    stops = [0, near(0.10, 0.86), near(0.5, 0.92), near(0.9, 0.86), near(0.97, 0.45), near(0.9, 0.08)]
    road = set()
    for a, b in zip(stops, stops[1:]):                        # straightest route between two stops
        best, heap = {}, [(0, a, None)]
        while b not in best:
            d, v, u = heapq.heappop(heap)
            if v not in best:
                best[v] = u
                for z in link[v]:
                    heapq.heappush(heap, (d + math.dist(pts[v], pts[z]) ** 1.4, z, v))
        while b != a:
            road.add((min(b, best[b]), max(b, best[b])))
            b = best[b]
    edges = [(i, j, max(1, round(math.dist(pts[i], pts[j]) * (0.2 if (i, j) in road else 1))))
             for i in link for j in link[i] if i < j]
    return pts, edges, road


def parents(r, algorithm, source=0):
    """Tree built by an algorithm, from the lists and the results of the library."""
    lists = [[d for d, _ in row] for row in r["lists"]]
    par = {source: -1}
    if algorithm == "dijkstra":
        par = {v: p for v, p in enumerate(r["pred"])}
    elif algorithm == "bfs":
        queue, hops = [source], {source: 0}
        for v in queue:
            for u in lists[v]:
                if u not in par:
                    par[u], hops[u] = v, hops[v] + 1
                    queue.append(u)
        assert [hops[v] for v in range(len(lists))] == r["bfs"]
    else:
        stack = [source]
        for v in r["dfs"][0][1:]:
            while v not in lists[stack[-1]]:                  # finished vertices leave the stack
                stack.pop()
            par[v] = stack[-1]
            stack.append(v)
    return par


# ---------- figure 1: one network, two memories ----------

def banner(f):
    pts, edges, _ = network()
    nv = len(pts)
    r = trace(nv, False, 0, edges)
    cell, y0 = 4, 6                                           # 4 units = 4 bytes
    at = [(10 + x * 1.2, y0 + 4 + y * 1.05) for x, y in pts]
    xm, xl = 452, 776
    v = max((i for i in range(nv) if 330 < at[i][0] < 385), key=lambda i: len(r["lists"][i]))
    near = {d for d, _ in r["lists"][v]}

    for a, b, _ in edges:
        hot = v in (a, b)
        f.line(*at[a], *at[b], "ink" if hot else "ink2", 3 if hot else 1.5, "round")
    for i, p in enumerate(at):
        f.circle(*p, 6.5 if i == v else 5, "ink" if i == v or i in near else "bg", "ink", 2)

    ym = y0 + (v + 0.5) * cell                                # the row of vertex v in both memories
    f.path(f"M{n(at[v][0] + 9)} {n(at[v][1])}C{xm - 30} {n(at[v][1])} {xm - 45} {n(ym)} {xm - 6} {n(ym)}", None, "ink", 1.3)
    f.line(xm + nv * cell + 6, ym, xl - 6, ym, "ink", 1.3, "round")

    for i in range(nv):
        y = y0 + (i + 0.5) * cell
        f.line(xm, y, xm + nv * cell, y, "rule", 2.8, dash=f"{cell - 1} 1")
        for j, used in enumerate(r["rows"][i]):
            if used:
                f.add(f'<rect x="{xm + j * cell}" y="{n(y - 1.6)}" width="{cell - 0.8}" height="3.2" fill="{f.col("mat2" if i == v else "mat1")}"/>')
        for j in range(len(r["lists"][i])):
            f.add(f'<rect x="{xl + j * 4 * cell}" y="{n(y - 1.6)}" width="{4 * cell - 1.2}" height="3.2" fill="{f.col("lst2" if i == v else "lst1")}"/>')

    used = sum(map(sum, r["rows"]))
    for x, a, b in [(at[0][0] - 5, "one network", f"{nv} vertices, {len(edges)} edges"),
                    (xm, "in a matrix", f"{nv * nv:,} cells of 4 bytes, {100 * used / nv ** 2:.0f} % used"),
                    (xl, "in lists", f"{used} nodes of 16 bytes")]:
        f.text(x, 292, a, 20, "sansb")
        f.text(x, 314, b, 15.5, "sans", "ink2")


# ---------- figure 2: one graph at four depths ----------

def architecture(f):
    r = trace(5, True, 0, G5)
    weight = {(u, v): w for u, v, w in G5}
    cx = [262, 472, 682, 892]
    libs = ["GrapheMatrice", "GrapheListe", "GrapheValueListe", "GrapheValueMatrice"]
    tone = ["mat1", "lst1", "lst2", "mat2"]
    wash = ["matw", "lstw", "lstw2", "matw2"]
    onc = ["on1", "on1", "on2", "on2"]
    y_lens, rad, y_pin, y_row, pitch, y_bot = 140, 82, 330, 420, 32, 576

    # level names
    def level(y, name, *lines):
        f.text(0, y, name, 24, "serifb")
        for i, s in enumerate(lines):
            f.text(0, y + 22 + 19 * i, s, 15, "sans", "ink2")

    level(128, "Algorithms", "four questions,", "one graph")
    level(300, "Interface", "one dot is one", "public function")
    level(402, "Structures", "the same graph,", "stored four ways")
    level(626, "Memory", "one row, one node,", "drawn to scale")

    # streams: from the two functions used by the algorithms up to the lenses
    gap = 11.2
    def stream(x0, x1, fill, w0=22, w1=76):
        p0, p3 = (x0, y_pin), (x1, y_lens + rad * 0.62)
        curve = lambda t: bezier(p0, (x0, y_pin - 62), (x1, p3[1] + 66), p3, t)
        f.path(ribbon(curve, lambda t: w0 + (w1 - w0) * max(0, (t - 0.45) / 0.55) ** 2.2), fill)

    for k in (0, 1, 2):
        stream(cx[1] + gap / 2, cx[k], "lstw")
    stream(cx[2] + gap / 2, cx[3], "lstw2")

    # bodies: jars that hold each structure, with the interface as their rim
    for k, x in enumerate(cx):
        h, s = 97, 86
        f.path(f"M{x - s} {y_pin}C{x - s} {y_pin + 26} {x - h} {y_pin + 22} {x - h} {y_pin + 54}"
               f"L{x - h} {y_bot - 22}Q{x - h} {y_bot} {x - h + 22} {y_bot}L{x + h - 22} {y_bot}"
               f"Q{x + h} {y_bot} {x + h} {y_bot - 22}L{x + h} {y_pin + 54}"
               f"C{x + h} {y_pin + 22} {x + s} {y_pin + 26} {x + s} {y_pin}Z", wash[k])

    # interface: one dot per public function
    counts = [12, 13, 15, 14]
    for k, x in enumerate(cx):
        m = counts[k]
        first = -(m - 1) / 2 if k in (0, 3) else (-6 if k == 1 else -7)
        for i in range(m):
            px = x + (first + i) * gap
            used = k in (1, 2) and first + i in (0, 1)
            extra = k in (2, 3) and i < 2
            f.circle(px, y_pin, 4.7, "ink" if used else (tone[k] if extra else "bg"), "ink" if used else tone[k], 1.8)
        f.text(x, y_pin + 45, libs[k], 15.5, "monob", anchor="middle")
    for k in (1, 2):
        f.text(cx[k] + 27, y_pin - 14, "ordre", 14.5, "mono")
        f.text(cx[k] - 15, y_pin - 14, "voisins", 14.5, "mono", anchor="end")
    for k in (0, 3):
        f.text(cx[k], y_pin - 14, "no neighbour iterator", 14.5, "sans", "ink2", "middle")

    # structures: row i is at the same height in the four drawings
    for i in range(5):
        y = y_row + i * pitch
        for k in (0, 3):                                     # matrices
            f.text(cx[k] - 80, y + 5.2, str(i), 15, "sans", "ink2", "middle")
            for j in range(5):
                x = cx[k] - 52 + j * 31
                if r["rows"][i][j]:
                    f.circle(x, y, 12.2, tone[k])
                    f.text(x, y + 5.3, str(weight[i, j]) if k == 3 else "1", 15, "sansb", onc[k], "middle")
                else:
                    f.circle(x, y, 2.1, "faint")
        for k in (1, 2):                                     # lists
            x0, step = cx[k] - 72, 54
            row = r["lists"][i]
            xe = x0 + 20 + len(row) * step + (6 if row else 0)
            f.line(x0, y, xe, y, tone[k], 2.4)
            f.line(xe, y - 6.5, xe, y + 6.5, tone[k], 2.4, "round")
            f.circle(x0, y, 11.5, "bg", tone[k], 2.4)
            f.text(x0, y + 5.2, str(i), 15, "sans", "ink", "middle")
            for j, (d, w) in enumerate(row):
                x = x0 + (j + 1) * step
                f.circle(x, y, 12.5, tone[k])
                f.text(x, y + 5.3, str(d), 15, "sansb", onc[k], "middle")
                if k == 2:
                    f.text(x - step / 2, y - 5.5, str(w), 14, "sans", "ink", "middle")

    # reference graph
    gx, gy, gs = 64, 520, 66
    pos = [(gx + a * gs * 1.02, gy + b * gs) for a, b in P5]
    for u, v, w in G5:
        f.path(taper(pos[u], pos[v], 12.5, 6, 1.4), "ink2")
    offs = {(0, 1): (-9, -8), (0, 2): (-8, 13), (2, 1): (8, 5), (1, 3): (6, -4), (2, 3): (8, 12), (3, 4): (9, 6)}
    for u, v, w in G5:
        x, y = (pos[u][0] + pos[v][0]) / 2, (pos[u][1] + pos[v][1]) / 2
        dx, dy = offs[u, v]
        f.text(x + dx, y + dy, str(w), 14, "sans", "ink", "middle", halo="bg")
    for i, (x, y) in enumerate(pos):
        f.circle(x, y, 12.5, "ink")
        f.text(x, y + 5.3, str(i), 15, "sansb", "bg", "middle")

    # lenses: each algorithm writes its result on the graph
    order = {v: str(i + 1) for i, v in enumerate(r["dfs"][0])}
    titles = [("Depth-first", "in what order?", order),
              ("Breadth-first", "how many hops?", {i: str(d) for i, d in enumerate(r["bfs"])}),
              ("Connectivity", "is it in one piece?", {i: "" for i in range(5)}),
              ("Dijkstra", "at what cost?", {i: str(d) for i, d in enumerate(r["dijkstra"])})]
    tree = {(r["pred"][v], v) for v in range(5) if r["pred"][v] >= 0}
    bfs_tree = {(0, 1), (0, 2), (1, 3), (3, 4)}
    dfs_tree = {(0, 2), (2, 3), (3, 4), (2, 1)}
    for k, x in enumerate(cx):
        title, question, label = titles[k]
        f.text(x, 24, title, 20, "sansb", anchor="middle")
        f.text(x, 45, question, 15.5, "sans", "ink2", "middle")
        f.circle(x, y_lens, rad, "bg", "lst1" if k < 3 else "lst2", 2.4)
        pos = [(x + a * rad * 0.94 + 2, y_lens + b * rad * 0.94) for a, b in P5]
        if k == 2:
            hull = "M" + "L".join(f"{pos[i][0]:.1f} {pos[i][1]:.1f}" for i in (0, 1, 4, 3, 2)) + "Z"
            f.path(hull, "alg", "alg", 39)
            f.path(hull, "algw", "algw", 35)
        chosen = [dfs_tree, bfs_tree, set(), tree][k]
        for u, v, _ in G5:
            if (u, v) not in chosen:
                f.path(taper(pos[u], pos[v], 12.5, 5, 1.2), "alg" if k == 2 else "edge")
        for u, v in chosen:
            f.path(taper(pos[u], pos[v], 11, 9, 3.4), "alg")
        for i, (px, py) in enumerate(pos):
            f.circle(px, py, 13, "alg")
            f.text(px, py + 5.4, label[i], 15.5, "sansb", "ona", "middle")

    # memory: bytes of one stored element, same scale everywhere
    yb, hb, byte = 612, 24, 10.5
    for k, x in enumerate(cx):
        if k in (0, 3):
            vals = r["rows"][0] if k == 0 else [weight.get((0, j), 0) for j in range(5)]
            fields = [(4, str(v), "full" if v else "zero") for v in vals]
        else:
            fields = [(4, "dest", "full"), (4, "poids" if k == 2 else "unused", "full" if k == 2 else "hole"), (8, "suivant", "full")]
        total = sum(b for b, _, _ in fields) * byte
        px = x - total / 2
        for b, lab, kind in fields:
            w = b * byte
            f.add(f'<rect x="{px + 1:.1f}" y="{yb}" width="{w - 2:.1f}" height="{hb}" '
                  f'fill="{f.col(tone[k]) if kind == "full" else f.col("bg")}" '
                  f'stroke="{f.col(tone[k])}" stroke-width="1.6"/>')
            if kind == "hole":
                for q in range(1, 5):
                    f.line(px + 1 + q * (w - 2) / 5 - 6, yb + hb - 2, px + 1 + q * (w - 2) / 5 + 6, yb + 2, tone[k], 1.4)
            f.text(px + w / 2, yb + hb + 18, lab, 14, "sans", "ink2" if kind == "hole" else "ink", "middle")
            px += w
        cap = ["row 0: 5 cells, 20 bytes", "one node: 16 bytes", "one node: 16 bytes", "row 0: 5 cells, 20 bytes"][k]
        f.text(x, yb + hb + 42, cap, 15, "sans", "ink2", "middle")


# ---------- figure 3: the public interface as a transit map ----------

def interface(f):
    names = ["creer", "detruire", "ajouter_sommet", "supprimer_sommet", "ajouter_arc", "supprimer_arc",
             "existe_arc", "obtenir_poids", "modifier_poids", "degre_sortant", "degre_entrant", "degre",
             "est_oriente", "ordre", "voisins"]
    lines = [("GrapheMatrice", "mat1", 12), ("GrapheValueMatrice", "mat2", 14),
             ("GrapheValueListe", "lst2", 15), ("GrapheListe", "lst1", 13)]
    x0, dx, y0, dy, sw = 230, 45, 132, 24, 7
    xs = [x0 + i * dx for i in range(15)]
    ys = [y0 + i * dy for i in range(4)]
    yb = [ys[3] + 84, ys[3] + 84 + 78]                        # return tracks: GrapheListe, GrapheValueListe
    xr = xs[14] + 40

    # tracks
    for k, (name, tone, count) in enumerate(lines):
        y = ys[k]
        f.text(x0 - 58, y + 5, name, 15, "monob", anchor="end")
        f.text(x0 - 27, y + 5, str(count), 15, "sans", "ink2", "end")
        if k < 2:                                             # the matrix lines end after "ordre"
            xe = xs[13] + 24
            f.line(x0 - 14, y, xe, y, tone, sw)
            f.line(xe, y - 8, xe, y + 8, tone, 4, "round")
        else:                                                 # the list lines continue to the algorithms
            back = yb[0] if k == 3 else yb[1]
            r = (back - y) / 2
            end = {3: 164, 2: 662}[k]
            f.path(f"M{x0 - 14} {y}H{xr}A{n(r)} {n(r)} 0 0 1 {xr} {back}H{end}", None, tone, sw, "butt")

    # stations: a capsule covers the lines that offer the function
    for i, name in enumerate(names):
        a, b = (1, 2) if name.endswith("poids") else (2, 3) if name == "voisins" else (0, 3)
        used = name in ("ordre", "voisins")
        f.pill(xs[i] - 7.5, ys[a] - 7.5, 15, ys[b] - ys[a] + 15, "ink" if used else "bg", "ink", 2.4)
        if name == "voisins":
            f.text(xs[i] + 4, ys[3] + 32, name, 15, "monob", anchor="middle")
        else:
            f.text(xs[i] + 3, ys[0] - 16, name, 15, "monob" if used else "mono", rotate=-45)

    # zones, as in the headers
    zones = [("life cycle", 0, 1), ("vertices", 2, 3), ("arcs", 4, 6), ("weights", 7, 8), ("queries", 9, 13)]
    for label, a, b in zones:
        y = ys[3] + 22
        f.line(xs[a] - 9, y, xs[b] + 9, y, "ink2", 1.2)
        f.text((xs[a] + xs[b]) / 2, y + 18, label, 15, "sans", "ink2", "middle")

    f.text(xs[13] + 36, ys[0] + 5, "no neighbour iterator:", 14.5, "sans", "ink2")
    f.text(xs[13] + 36, ys[1] + 1, "no algorithm runs here", 14.5, "sans", "ink2")

    # both connectivity tests run bfs_distances: the line forks after it
    xb, xf = 532, 164
    f.path(f"M{xb - 82} {yb[0]}C{xb - 152} {yb[0]} {xb - 152} {yb[1]} {xb - 222} {yb[1]}H{xf}", None, "lst1", sw, "butt")

    # algorithms
    for x, y, name, what in [
            (818, yb[0], "dfs_composantes_connexes", "visits and prints each component"),
            (662, yb[1], "dijkstra", "lowest cost and predecessor of each vertex"),
            (xb, yb[0], "bfs_distances", "hops from one source"),
            (xf, yb[0], "graphe_liste_est_connexe", "one BFS, from vertex 0"),
            (xf, yb[1], "graphe_liste_est_fortement_connexe", "one BFS from every vertex")]:
        f.circle(x, y, 10, "alg", "bg", 3)
        f.text(x, y + 29, name, 15, "monob", anchor="middle")
        f.text(x, y + 48, what, 15, "sans", "ink2", "middle")


# ---------- figure 4: deleting a vertex ----------

def deletion(f):
    states = [("before", "vertex 1 will be deleted", trace(5, True, 0, G5), {}),
              ("after", "the last vertex, 4, is now vertex 1", trace(5, True, 0, G5, delete=1), {4: 1})]
    arcs = [[(u, v, w) for u, v, w in G5], [(u, v, w) for u, v, w in G5 if 1 not in (u, v)]]
    for k, (title, what, r, new) in enumerate(states):
        x0 = 352 * k
        f.text(x0, 18, title, 20, "sansb")
        f.text(x0, 40, what, 15.5, "sans", "ink2")
        # the network
        pos = [(x0 + 138 + a * 116, 124 + b * 76) for a, b in P5]
        for u, v, w in G5:
            gone = 1 in (u, v)
            if gone:
                if k == 0:
                    f.path(taper(pos[u], pos[v], 13, 5, 1.2), "edge")
            else:
                f.path(taper(pos[u], pos[v], 13, 6, 1.4), "ink2")
        for i, (x, y) in enumerate(pos):
            if i == 1:
                f.circle(x, y, 12, "bg", "faint", 1.8)
                if k == 0:
                    f.text(x, y + 5.3, "1", 15, "sansb", "ink2", "middle")
            else:
                if i == 4:
                    f.circle(x, y, 18, None, "ink", 1.8)
                f.circle(x, y, 13, "ink")
                f.text(x, y + 5.3, str(new.get(i, i)), 15, "sansb", "bg", "middle")
        # the matrix and the lists
        m, y0, p = len(r["rows"]), 264, 30
        xm, xl = x0 + 40, x0 + 218
        moved = 4 if k == 0 else 1
        f.pill(xm - 32, y0 + moved * p - 14, 27 * m + 26, 28, "matw2")
        f.pill(xm + moved * 27 - 13.5, y0 - 42, 27, p * m + 26, "matw2")
        f.pill(xl - 14, y0 + moved * p - 14, 118, 28, "lstw2")
        weight = {(i, d): w for i, row in enumerate(r["lists"]) for d, w in row}
        for j in range(m):
            f.text(xm + j * 27, y0 - 22, str(j), 15, "sansb" if j == moved else "sans", "ink" if j == moved else "ink2", "middle")
        for i in range(m):
            y = y0 + i * p
            f.text(xm - 19, y + 5.2, str(i), 15, "sansb" if i == moved else "sans", "ink" if i == moved else "ink2", "middle")
            for j in range(m):
                x = xm + j * 27
                gone = k == 0 and 1 in (i, j)
                if (i, j) in weight:
                    f.circle(x, y, 11.6, "bg" if gone else "mat2", "faint" if gone else None, 1.6)
                    f.text(x, y + 5.2, str(weight[i, j]), 14.5, "sansb", "ink2" if gone else "on2", "middle")
                else:
                    f.circle(x, y, 2, "faint")
            row, gone = r["lists"][i], k == 0 and i == 1
            xe = xl + 18 + len(row) * 40
            f.line(xl, y, xe, y, "faint" if gone else "lst2", 2.2)
            f.line(xe, y - 6, xe, y + 6, "faint" if gone else "lst2", 2.2, "round")
            f.circle(xl, y, 11, "bg", "faint" if gone else "lst2", 2.2)
            f.text(xl, y + 5.2, str(i), 15, "sans", "ink2" if gone else "ink", "middle")
            for j, (d, w) in enumerate(row):
                x, dead = xl + (j + 1) * 40, k == 0 and 1 in (i, d)
                f.circle(x, y, 11.6, "bg" if dead else "lst2", "faint" if dead else None, 1.6)
                f.text(x, y + 5.2, str(d), 14.5, "sansb", "ink2" if dead else "on2", "middle")


# ---------- figure 5: three algorithms on one network ----------

def clip(poly, a, b):
    """Part of a convex polygon that is nearer to a than to b."""
    mx, my, dx, dy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, b[0] - a[0], b[1] - a[1]
    side = lambda p: (p[0] - mx) * dx + (p[1] - my) * dy
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        sp, sq = side(p), side(q)
        if sp <= 0:
            out.append(p)
        if sp * sq < 0:
            t = sp / (sp - sq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def mix(a, b, t):
    ca, cb = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ca, cb))


def traversals(f):
    pts, edges, road = network()
    r = trace(len(pts), False, 0, edges)
    order = [0] * len(pts)
    for i, v in enumerate(r["dfs"][0]):
        order[v] = i + 1
    assert r["connected"] and len(r["dfs"]) == 1
    panels = [
        ("Depth-first", "goes as deep as it can, then backs up", "dfs", order, "visited first", "last"),
        ("Breadth-first", "spreads one hop at a time", "bfs", r["bfs"], "0 hops", str(max(r["bfs"]))),
        ("Dijkstra", "spreads by cost; the outlined road is cheap", "dijkstra", r["dijkstra"], "cost 0", str(max(r["dijkstra"])))]
    y0, rad = 88, 29
    for k, (title, what, key, value, first, last) in enumerate(panels):
        x0 = k * 339
        at = [(x0 + rad + x * 0.88, y0 + y * 0.96) for x, y in pts]
        par = parents(r, key)
        lo, hi = min(value), max(value)
        # README version: vertices appear in the order in which the algorithm visits them,
        # once, in less than five seconds (WCAG 2.2.2 asks for a pause button beyond that)
        visited = {"dfs": r["dfs"][0], "bfs": list(par), "dijkstra": sorted(par, key=lambda v: value[v])}[key]
        when = {v: 0.4 + 0.065 * i for i, v in enumerate(visited)} if f.outline else dict.fromkeys(par)
        tone = lambda v: mix(f.c["ramp0"], f.c["ramp1"], (v - lo) / (hi - lo))
        for i, p in enumerate(at):                            # one cell per vertex
            cell = [(p[0] + rad * math.cos(a * math.pi / 18), p[1] + rad * math.sin(a * math.pi / 18)) for a in range(36)]
            for j, q in enumerate(at):
                if j != i and math.dist(p, q) < 2 * rad:
                    cell = clip(cell, p, q)
            shape = "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in cell) + "Z"
            if f.outline:
                f.path(shape, "idle", "bg", 1.3)
            f.path(shape, tone(value[i]), "bg", 1.3, at=when[i])
        for u, v, w in edges:
            if key == "dijkstra" and (u, v) in road:
                f.line(*at[u], *at[v], "bg", 10, "round")
            if f.outline or (par[v] != u and par[u] != v):
                f.line(*at[u], *at[v], "ink2", 0.9, dash="1 3")
        size = [1] * len(pts)
        for v in sorted(range(len(pts)), key=lambda v: -value[v]):
            if par[v] >= 0:
                size[par[v]] += size[v]
        for v, u in par.items():
            if u >= 0:
                f.line(*at[u], *at[v], "ink", 1.3 + 0.62 * math.sqrt(size[v]), "round", at=when[v])
        for i, p in enumerate(at):
            f.circle(*p, 2.6, "ink")
        f.circle(*at[0], 7, "bg", "ink", 3)
        f.text(x0, 18, title, 20, "sansb")
        f.text(x0, 40, what, 15.5, "sans", "ink2")
        # scale
        yl, xl, wl, steps = 355, x0 + text_width(first, 15) + 10, 120, (hi if key == "bfs" else 24)
        f.text(x0, yl + 11, first, 15)
        for q in range(steps + 1):
            f.add(f'<rect x="{n(xl + q * wl / (steps + 1))}" y="{yl}" width="{n(wl / (steps + 1) + (-1 if key == "bfs" else 0.4))}" '
                  f'height="14" fill="{tone(lo + (hi - lo) * q / steps)}"/>')
        f.text(xl + wl + 8, yl + 11, last, 15)


# ---------- figure 6: measurements ----------

def read_csv(name):
    with open(os.path.join(ROOT, "Evaluation", "results", name + ".csv")) as fh:
        return list(csv.DictReader(fh))


def measurements(f):
    top, h, w = 84, 200, 236
    logpos = lambda v, a, b, size: size * (math.log10(v) - math.log10(a)) / (math.log10(b) - math.log10(a))

    def head(x, title, what):
        f.text(x, 18, title, 20, "sansb")
        f.text(x, 40, what, 15.5, "sans", "ink2")

    def axes(x0, xa, xb, xt, ya, yb, yt, xlabel):
        for v, lab in yt:
            y = top + h - logpos(v, ya, yb, h)
            f.line(x0, y, x0 + w, y, "rule", 1)
            f.text(x0 - 8, y + 5, lab, 14.5, "sans", "ink2", "end")
        for v, lab in xt:
            f.text(x0 + logpos(v, xa, xb, w), top + h + 22, lab, 14.5, "sans", "ink2", "middle")
        f.text(x0 + w / 2, top + h + 43, xlabel, 14.5, "sans", "ink2", "middle")
        return lambda x, y: (x0 + logpos(x, xa, xb, w), top + h - logpos(y, ya, yb, h))

    def curve(points, tone, dots=True):
        f.path("M" + "L".join(f"{n(a)} {n(b)}" for a, b in points), None, tone, 2.4)
        for a, b in points if dots else []:
            f.circle(a, b, 4.6, tone, "bg", 1.6)

    # memory
    x0 = 58
    head(0, "Memory", "1,000 vertices")
    at = axes(x0, 0.1, 100, [(0.1, "0.1 %"), (1, "1 %"), (10, "10 %"), (100, "100 %")],
              0.03, 100, [(0.1, "0.1 MB"), (1, "1 MB"), (10, "10 MB"), (100, "100 MB")], "share of the possible arcs that exist")
    rows = [r for r in read_csv("memoire") if r["densite"] not in ("0.080", "0.100", "0.150", "0.200")]
    x, _ = at(12.5, 1)
    f.line(x, top - 12, x, top + h, "ink2", 1.2)
    f.text(x - 7, top - 7, "equal at 12.5 %", 14.5, "sans", "ink", "end", halo="bg")
    curve([at(100 * float(r["densite"]), int(r["octets_matrice"]) / 1e6) for r in rows], "mat")
    curve([at(100 * float(r["densite"]), int(r["octets_liste"]) / 1e6) for r in rows], "lst")
    f.text(at(0.2, 1)[0] - 4, at(1, 4.02)[1] - 12, "matrix", 15.5, "sansb")
    f.text(at(1.0, 1)[0] + 12, at(1, 0.33)[1] + 8, "lists", 15.5, "sansb")

    # time
    x0 = 400
    head(x0 - 58, "Traversal time", "8 arcs per vertex")
    at = axes(x0, 850, 38000, [(1000, "1,000"), (4000, "4,000"), (16000, "16,000")],
              0.006, 5000, [(0.01, "0.01 ms"), (1, "1 ms"), (100, "100 ms")], "vertices")
    rows = read_csv("parcours")
    for key, name in (("dijkstra_us", "Dijkstra"), ("bfs_us", "BFS")):
        pts = [at(int(r["sommets"]), float(r[key]) / 1000) for r in rows]
        curve(pts, "alg")
        f.text(pts[2][0] - 8, pts[2][1] - 13, name, 15.5, "sansb", anchor="end", halo="bg")
        ms = float(rows[-1][key]) / 1000
        f.text(pts[-1][0] + 5, pts[-1][1] - 12, f"{ms / 1000:.2f} s" if ms > 1000 else f"{ms:.1f} ms", 14.5, "sans", anchor="end", halo="bg")

    # queries
    x0 = 700
    head(x0, "One query", "2,000 vertices, 16 arcs per vertex")
    lo, hi, wq = 1, 1e5, 286
    for v, lab in ((1, "1 ns"), (100, "100 ns"), (10000, "10,000 ns")):
        x = x0 + 14 + logpos(v, lo, hi, wq)
        f.line(x, top - 6, x, top + h, "rule", 1)
        f.text(x, top + h + 22, lab, 14.5, "sans", "ink2", "middle")
    rows = {r["operation"]: r for r in read_csv("requetes") if r["degre_moyen"] == "16"}
    for i, op in enumerate(("existe_arc", "degre_sortant", "degre_entrant")):
        y = top + 44 + i * 66
        tm, tl = float(rows[op]["ns_matrice"]), float(rows[op]["ns_liste"])
        a, b = [x0 + 14 + logpos(t, lo, hi, wq) for t in (tm, tl)]
        f.line(a, y, b, y, "faint", 2.4)
        f.circle(a, y, 7, "mat", "bg", 1.6)
        f.circle(b, y, 7, "lst", "bg", 1.6)
        f.text(x0, y - 18, op, 15, "mono", halo="bg")
        verdict = f"matrix {tl / tm:.0f}× faster" if tm < tl else f"lists {tm / tl:.0f}× faster"
        f.text(1000, y - 18, verdict, 15, "sans", "ink2", "end", halo="bg")
        if i == 0:
            f.text(a - 7, y + 23, "matrix", 15, "sansb", halo="bg")
            f.text(b - 7, y + 23, "lists", 15, "sansb", halo="bg")


# ---------- figure 7: cheapest attack path ----------

ICONS = {"attacker": "hat-glasses", "VPN gateway": "globe-lock", "web server": "globe", "mail server": "mail",
         "workstation": "monitor", "helpdesk PC": "headset", "app server": "app-window", "file server": "folder",
         "database": "database", "backup server": "hard-drive", "jump host": "terminal", "domain controller": "key-round"}
PLACES = {"attacker": (0, 0.50), "VPN gateway": (0.21, 0.10), "mail server": (0.21, 0.50), "web server": (0.21, 0.92),
          "workstation": (0.42, 0.42), "app server": (0.42, 0.92), "helpdesk PC": (0.61, 0.27), "file server": (0.61, 0.62),
          "database": (0.61, 0.92), "jump host": (0.80, 0.10), "backup server": (0.80, 0.76), "domain controller": (1, 0.42)}


def icon(f, name, x, y, size, color):
    svg = open(os.path.join(HERE, "icons", ICONS[name] + ".svg")).read()
    inner = " ".join(svg[svg.index(">", svg.index("<svg")) + 1:svg.index("</svg>")].split())
    inner = inner.replace("currentColor", f.col(color))
    k = size / 24
    f.add(f'<g transform="translate({n(x - size / 2)} {n(y - size / 2)}) scale({n(k)})" fill="none" '
          f'stroke="{f.col(color)}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{inner}</g>')


def attack(f):
    source = open(os.path.join(ROOT, "Evaluation", "attack_path.c")).read()
    names = re.findall(r'"([^"]+)"', source[source.index("nom[NB]"):source.index("};", source.index("nom[NB]"))])
    ids = [x.strip() for x in re.search(r"enum \{(.*?)NB \}", source, re.S).group(1).split(",") if x.strip()]
    of = dict(zip(ids, names))
    arcs = [(of[a], of[b], int(w)) for a, b, w in re.findall(r"\{ (\w+), (\w+), (\d+) \}", source)]
    exe = os.path.join(tempfile.mkdtemp(), "attack")
    lib = [os.path.join(ROOT, "Libraries", x + ".c") for x in ("GrapheListe", "GrapheValueListe")]
    alg = [os.path.join(ROOT, "Algorithms", x + ".c") for x in ("algos_non_values", "algos_values")]
    subprocess.run(["gcc", "-std=c11", "-I", os.path.join(ROOT, "Libraries"), *lib, *alg,
                    os.path.join(ROOT, "Evaluation", "attack_path.c"), "-o", exe], check=True)
    out = subprocess.run([exe], capture_output=True, text=True, check=True).stdout
    found = [(int(e), int(k), p.split(" > ")) for e, k, p in re.findall(r"effort (\d+) in (\d+) steps: (.*)", out)]

    def network(x0, y0, w, h, r, path, big, cut=None, isolated=None):
        at = {k: (x0 + a * w, y0 + b * h) for k, (a, b) in PLACES.items()}
        steps = set(zip(path, path[1:]))
        for u, v, c in arcs:
            hot, dead = (u, v) in steps, (u, v) == cut or isolated in (u, v)
            bend = {("VPN gateway", "jump host"): 0.03}.get((u, v), 0)
            if dead:
                f.line(*at[u], *at[v], "faint", 1.4, dash="2 5", cap="round")
            else:
                f.path(taper(at[u], at[v], r + 2, (12 if hot else 6) * (r / 23) ** 0.6, (4 if hot else 1.3) * (r / 23) ** 0.6, bend),
                       "alg" if hot else "edge")
        for u, v, c in arcs if big else []:
            (xa, ya), (xb, yb) = at[u], at[v]
            d = math.dist(at[u], at[v])
            nx, ny = -(yb - ya) / d, (xb - xa) / d
            side = 1 if ny < 0 or (u, v) == ("helpdesk PC", "jump host") else -1
            side *= -1 if (u, v) == ("attacker", "web server") else 1
            t = 0.64 if (u, v) == ("workstation", "file server") else 0.5
            f.text(xa + t * (xb - xa) + side * nx * 15, ya + t * (yb - ya) + side * ny * 15 + 5, str(c), 15.5,
                   "sansb" if (u, v) in steps else "sans", "ink", "middle", halo="bg")
        if cut:
            (xa, ya), (xb, yb) = at[cut[0]], at[cut[1]]
            mx, my = xa + 0.42 * (xb - xa), ya + 0.42 * (yb - ya)
            f.circle(mx, my, 8, "bg")
            f.path(f"M{n(mx - 5)} {n(my - 5)}l10 10M{n(mx + 5)} {n(my - 5)}l-10 10", None, "ink", 2.6)
        for name, (x, y) in at.items():
            hot = name in path
            if name == isolated:
                f.circle(x, y, r, "bg", "faint", 1.6)
                icon(f, name, x, y, r * 1.08, "faint")
                continue
            f.circle(x, y, r, "alg" if hot else "bg", "alg" if hot else "ink2", 1.8)
            icon(f, name, x, y, r * 1.08, "ona" if hot else "ink")
            if big:
                font = "sansb" if hot else "sans"
                if name == "attacker":
                    f.text(0, y + r + 16, name, 15, font)
                elif name == "domain controller":
                    for i, word in enumerate(name.split()):
                        f.text(x + 42, y + r + 17 + 18 * i, word, 15, font, anchor="end")
                else:
                    above = name in ("VPN gateway", "jump host")
                    f.text(x, y - r - 9 if above else y + r + 18, name, 15, font, anchor="middle", halo="bg")

    e0, k0, p0 = found[0]
    f.text(0, 18, f"Cheapest attack path: effort {e0}, {k0} moves", 20, "sansb")
    f.text(0, 40, "numbers are the estimated effort of each move", 15.5, "sans", "ink2")
    network(30, 82, 540, 274, 23, p0, True)
    e1, k1, p1 = found[1]
    f.text(640, 18, f"One move forbidden: effort {e1}", 20, "sansb")
    f.text(640, 40, "the helpdesk PC no longer reaches the jump host", 15.5, "sans", "ink2")
    network(654, 62, 332, 112, 12, p1, False, cut=("helpdesk PC", "jump host"))
    e2, k2, p2 = found[2]
    f.text(640, 224, f"One machine isolated: effort {e2}", 20, "sansb")
    f.text(640, 246, "the jump host is removed from the graph", 15.5, "sans", "ink2")
    network(654, 267, 332, 112, 12, p2, False, isolated="jump host")


FIGURES = {
    "banner": (banner, 1000, 320, "One network, two memories",
               "A road-like network of 64 vertices, next to its adjacency matrix, where 7 percent of the cells are used, "
               "and its adjacency lists, one short row of nodes per vertex. Areas are proportional to bytes."),
    "architecture": (architecture, 1000, 684, "Architecture of the library",
                     "One graph of five vertices at four depths. Memory: a row of the matrix takes 20 bytes and a list node 16. "
                     "Structures: GrapheMatrice, GrapheListe, GrapheValueListe and GrapheValueMatrice store the same graph. "
                     "Interface: 12, 13, 15 and 14 public functions. Algorithms: depth-first search, breadth-first search and "
                     "connectivity reach GrapheListe, and Dijkstra reaches GrapheValueListe, through ordre and voisins only."),
    "interface": (interface, 1000, 422, "The public interface as a transit map",
                  "Four lines, one per library, cross stations, one per function. Twelve stations serve the four lines. "
                  "Only the two list lines reach voisins and continue to the five algorithms."),
    "deletion": (deletion, 675, 402, "Deleting a vertex",
                 "Before and after the deletion of vertex 1: the last vertex, 4, takes number 1, so its row, its column "
                 "and its list move to position 1."),
    "traversals": (traversals, 1000, 370, "Three traversals of one network",
                   "Depth-first search follows long winding branches, breadth-first search spreads one hop at a time up to "
                   "9 hops, and Dijkstra's algorithm spreads by cost and follows a cheap road around the network."),
    "measurements": (measurements, 1000, 330, "Measurements",
                     "Memory: the matrix is constant at 4 megabytes, lists grow with density and cross it at 12.5 percent. "
                     "Time: at 32,000 vertices Dijkstra takes 2.05 seconds and breadth-first search 5.2 milliseconds. Queries: "
                     "the matrix is 17 times faster to test an arc, lists are 46 times faster to count outgoing arcs."),
    "attack": (attack, 1000, 386, "Cheapest attack path",
               "In a network of twelve vertices the cheapest path to the domain controller costs 12 in 5 moves. It costs 17 "
               "after one move is forbidden and 18 after the jump host is isolated."),
}


def main(names):
    os.makedirs(OUT, exist_ok=True)
    for name in names or FIGURES:
        draw, w, h, title, desc = FIGURES[name]
        for theme, suffix in ((LIGHT, "light"), (DARK, "dark")):
            f = Fig(w, h, theme, True, title, desc, pad=20)
            draw(f)
            with open(os.path.join(OUT, f"{name}-{suffix}.svg"), "w") as fh:
                fh.write(f.svg())
        f = Fig(w, h, LIGHT, False, title, desc)
        draw(f)
        svg = os.path.join(tempfile.gettempdir(), name + ".svg")
        with open(svg, "w") as fh:
            fh.write(f.svg())
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", os.path.join(OUT, name + ".pdf"), svg], check=True)
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
