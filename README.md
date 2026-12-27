# Graphs in C

*Bibliothèques C de gestion de graphes*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Report/figures/banner-dark.svg">
  <img alt="A road-like network of 64 vertices, its adjacency matrix with 7 % of the cells in use, and its adjacency lists. Areas are proportional to bytes." src="Report/figures/banner-light.svg" width="100%">
</picture>

A graph keeps only things and the connections between them, so the same algorithms serve roads, computer networks, social networks and the Web. This project stores a graph in four ways, as an adjacency matrix or as adjacency lists, with or without weights, behind one set of function names. Depth-first search, breadth-first search, connectivity tests and Dijkstra's algorithm run on top. Everything is written in C11, with the standard library only.

**[Read the report (PDF, 10 pages)](Report/Graph_Libraries_Report.pdf)** for the design, the verification, the measurements and the references. The original assignment is [here, in French](Bibliothques_C_de_gestion_de_graphes.pdf).

| Result | Meaning |
| :-- | :-- |
| **54 functions, 15 names** | the four libraries share one vocabulary |
| **12.5 %** | below this share of the possible arcs, lists take less memory than a matrix |
| **148 million comparisons** | made by the automatic test, all in agreement with a reference |
| **2.1 times faster** | breadth-first search on 32,000 vertices, if arcs are added vertex by vertex instead of in random order |

## Quick start

You need GCC or another C11 compiler. On Windows, use an MSYS2 MinGW-w64 terminal. From the root of the repository:

```bash
gcc -std=c11 -Wall -Wextra -I Libraries Libraries/*.c Algorithms/*.c -o graph_demo
./graph_demo
```

The demonstration builds one small graph with each library and prints what the functions return. This is its third part:

```text
=== Test GrapheValueListe + Dijkstra ===
Shortest distances from 0:
0 -> 0 : 0
0 -> 1 : 4
0 -> 2 : 3
0 -> 3 : 6
0 -> 4 : 13
```

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Report/figures/architecture-dark.svg">
  <img alt="Architecture of the library, drawn as one graph of five vertices at four depths: memory, structures, interface and algorithms. The algorithms reach the two list libraries through the functions voisins and ordre only. The two matrix libraries have no neighbour iterator." src="Report/figures/architecture-light.svg" width="100%">
</picture>

The figure follows one graph through the four levels of the library, from bottom to top.

- **Memory.** A matrix is made of rows of 4-byte cells, a list of separate 16-byte nodes. The weight fits in bytes that the unweighted node leaves unused.
- **Structures.** Four libraries hold the same graph. Blue is a matrix, orange is a set of lists, and the darker tone of each carries weights.
- **Interface.** One dot is one public function. The streams that come down from the algorithms end on two dots, `voisins` and `ordre`: the algorithms call nothing else.
- **Algorithms.** The same graph again, with the answer of each algorithm written on it: visit order, hops, connectivity, cost.

## Interface

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Report/figures/interface-dark.svg">
  <img alt="The public interface drawn as a transit map. Four lines, one per library, cross fifteen stations, one per function name. Only the two list lines reach the station voisins and continue to the five algorithms." src="Report/figures/interface-light.svg" width="100%">
</picture>

A function name is a prefix that names the library, followed by one of 15 suffixes. The prefixes are `graphe_matrice_`, `graphe_liste_`, `graphe_value_matrice_` and `graphe_value_liste_`. Every function except `creer` takes the graph as its first argument, which the table leaves out.

| Suffix | Effect |
| :-- | :-- |
| `creer(capacity, directed)` | creates a graph without vertices; `directed` is 1 or 0 |
| `detruire()` | frees the graph |
| `ajouter_sommet()` | adds a vertex and returns its number, or −1 if memory runs out |
| `supprimer_sommet(v)` | deletes `v`; the last vertex takes its number |
| `ajouter_arc(u, v)` | adds an arc, or an edge if the graph is undirected; weighted libraries take the weight as a third value |
| `supprimer_arc(u, v)` | deletes the arc or the edge |
| `existe_arc(u, v)` | returns 1 or 0 |
| `obtenir_poids(u, v)` | weighted only: returns the weight, or 0 without an arc; the list version is `obtenir_poids(u, v, &weight)` and returns 1 or 0 |
| `modifier_poids(u, v, w)` | weighted only: changes the weight, adds a missing arc, deletes the arc if `w` is 0 or less |
| `ordre()` | returns the number of vertices |
| `degre_sortant(v)`, `degre_entrant(v)` | return the number of arcs that leave or enter `v` |
| `degre(v)` | returns the degree of `v` in an undirected graph, and its out-degree in a directed one |
| `est_oriente()` | returns 1 if the graph is directed |
| `voisins(v)` | lists only: returns the first node of the neighbours of `v`; read `dest` (and `poids`), then follow `suivant` |

Vertices are numbered from 0. A call with a vertex that does not exist changes nothing, and returns 0 (`NULL` for `voisins`).

## Algorithms

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Report/figures/traversals-dark.svg">
  <img alt="Depth-first search, breadth-first search and Dijkstra's algorithm explore the same network of 64 vertices from the same source. The first follows long winding branches, the second spreads one hop at a time, the third spreads by cost along a cheap road." src="Report/figures/traversals-light.svg" width="100%">
</picture>

The three traversals repeat the same step: take a discovered vertex, look at its neighbours. They differ only in the vertex they take next: the most recent, the oldest, or the cheapest. The colours and the trees come from the results of the library.

| Function | Answer | Time |
| :-- | :-- | :-- |
| `dfs_composantes_connexes` | prints the vertices, one connected component per line | O(V+E) |
| `bfs_distances` | number of hops from one source, −1 if there is no path | O(V+E) |
| `graphe_liste_est_connexe` | is an undirected graph in one piece? | O(V+E) |
| `graphe_liste_est_fortement_connexe` | does a directed path join every pair of vertices? | O(V(V+E)) |
| `dijkstra` | lowest cost from one source, 10⁹ if there is no path, and the previous vertex on each path | O(V²+E) |

The algorithms have no header file yet, so a program declares the ones it calls:

```c
void dfs_composantes_connexes(GrapheListe *g);
void bfs_distances(GrapheListe *g, int source, int *dist);
int  graphe_liste_est_connexe(GrapheListe *g);
int  graphe_liste_est_fortement_connexe(GrapheListe *g);
void dijkstra(GrapheValueListe *g, int source, int *dist, int *pred);
```

The arrays `dist` and `pred` need one integer per vertex.

## Use it in your own program

This program looks for the cheapest path from vertex 0 to vertex 3 in an undirected graph.

```c
#include <stdio.h>
#include "GrapheValueListe.h"

void dijkstra(GrapheValueListe *g, int source, int *dist, int *pred);

int main(void) {
    GrapheValueListe *g = graphe_value_liste_creer(4, 0);  /* room for 4 vertices, undirected */
    for (int i = 0; i < 4; ++i)
        graphe_value_liste_ajouter_sommet(g);              /* numbered 0, 1, 2, 3 */

    graphe_value_liste_ajouter_arc(g, 0, 1, 10);           /* edge 0-1 of weight 10 */
    graphe_value_liste_ajouter_arc(g, 0, 2, 3);
    graphe_value_liste_ajouter_arc(g, 2, 1, 4);
    graphe_value_liste_ajouter_arc(g, 1, 3, 2);

    int dist[4], pred[4];
    dijkstra(g, 0, dist, pred);

    printf("cost from 0 to 3: %d\n", dist[3]);
    printf("path, from its end: 3");
    for (int v = pred[3]; v != -1; v = pred[v])
        printf(" < %d", v);
    printf("\n");

    graphe_value_liste_detruire(g);
    return 0;
}
```

Save it as `example.c` at the root of the repository, then compile it with the two files that it uses:

```bash
gcc -I Libraries example.c Libraries/GrapheValueListe.c Algorithms/algos_values.c -o example
./example
```

```text
cost from 0 to 3: 9
path, from its end: 3 < 1 < 2 < 0
```

The direct edge from 0 to 1 costs 10 and the detour through 2 costs 7, so the path takes the detour.

## Which library to choose

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Report/figures/measurements-dark.svg">
  <img alt="Three charts. Memory: a matrix is constant at 4 MB, lists grow with density and reach it at 12.5 %. Time: at 32,000 vertices Dijkstra takes 2.05 s and breadth-first search 5.2 ms. Queries: the matrix is 17 times faster to test an arc, lists are 46 times faster to count outgoing arcs." src="Report/figures/measurements-light.svg" width="100%">
</picture>

| You want to | Choose | Measured |
| :-- | :-- | :-- |
| store a sparse graph | lists | 57 times less memory when 0.2 % of the possible arcs exist |
| store a dense graph | matrix | 8 times less memory for a complete graph |
| test whether one arc exists | matrix | 2 ns against 35 ns |
| count the neighbours of a vertex | lists | 13 ns against 599 ns |
| run the algorithms above | lists | they do not accept a matrix yet |
| store weights | `GrapheValue…` | no extra memory on a 64-bit machine |

Memory was measured on 1,000 vertices, and time on 2,000 vertices with 16 arcs each. The machine is an Intel Xeon at 2.3 GHz under Linux, with GCC 13.3 and glibc 2.39; other machines will give other times. The values are in [`Evaluation/results`](Evaluation/results). To measure again:

```bash
gcc -std=c11 -O2 -I Libraries Evaluation/bench.c Libraries/*.c Algorithms/algos_*.c -o bench
./bench parcours
```

The argument is `parcours` (traversal time against size), `requetes` (time of one query), `localite` (effect of the insertion order) or `memoire` (memory against density). The last one works under Linux only, because it reads the counters of the glibc allocator.

## Why graphs matter

The library answers four questions that large systems ask every day.

| Question | Function | In practice |
| :-- | :-- | :-- |
| Which route is cheapest? | `dijkstra` | Each router of an OSPF network computes its routes with Dijkstra's algorithm ([RFC 2328](https://www.rfc-editor.org/rfc/rfc2328)). |
| How many steps apart? | `bfs_distances` | 721 million Facebook users are 4.74 hops apart on average ([Backstrom et al., 2012](https://arxiv.org/abs/1111.4570)). |
| Can I get there and back? | `graphe_liste_est_fortement_connexe` | In a crawl of 203 million web pages, 56 million form one strongly connected core ([Broder et al., 2000](https://doi.org/10.1016/S1389-1286(00)00083-9)). |
| How would an attacker get there? | `dijkstra`, `supprimer_arc` | In one organisation, removing well-chosen permissions cut by 96 % the machines able to start a large identity attack ([Dunagan et al., 2009](https://www.microsoft.com/en-us/research/?p=161506)). |

### An application: the cheapest attack path

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Report/figures/attack-dark.svg">
  <img alt="A company network of eleven machines and one attacker. The cheapest path to the domain controller costs 12 in five moves. It costs 17 after one move is forbidden, and 18 after the jump host is isolated." src="Report/figures/attack-light.svg" width="100%">
</picture>

In this invented network, an arc is a move open to an attacker and a weight is its effort. `dijkstra` finds the easiest path to the domain controller. Two more runs compare two defences: forbidding a single move raises the effort from 12 to 17, and isolating the whole jump host raises it to 18, only one more.

```bash
gcc -std=c11 -I Libraries Evaluation/attack_path.c Libraries/*.c Algorithms/algos_*.c -o attack
./attack
```

## Verification

The test gives the same random operations to the four libraries. After each operation, it compares everything they return with a simple reference model. It then compares the algorithms with independent ones (Floyd–Warshall, union–find) on 2,000 random graphs. It runs in less than a second.

```bash
gcc -std=c11 -O2 -I Libraries Evaluation/check.c Libraries/*.c Algorithms/algos_*.c -o check
./check
```

It exposed one defect, since corrected: in `GrapheValueListe`, `modifier_poids` changed the weight of an undirected edge in one direction only. The test does not cover repeated arcs, loops, failed allocations or graphs of more than 24 vertices.

The Windows programs, built with MinGW-w64, give the same results. They were run with Wine, not on Windows itself.

## Known limits

- After `supprimer_sommet(v)`, the vertex that had the highest number is called `v`. Update any number that your program keeps.
- An arc added twice counts once in a matrix and twice in a list.
- Weights and distances must stay below 10⁹, the value that `dijkstra` uses for "no path".
- Depth-first search is recursive, so its depth is limited by the call stack. A path of about 130,000 vertices exhausts the usual 8 MB under Linux, and a path of about 32,000 vertices the 2 MB of a Windows program.
- `ajouter_arc` does not report a failed allocation.

## Next steps

In order of expected benefit for the effort, as discussed in Section 9 of the report:

1. run the test automatically at every change;
2. give the four libraries one shared neighbour iterator, so that every algorithm also runs on a matrix;
3. replace the linear scan of `dijkstra` with a binary heap;
4. add a compact read-only format (compressed sparse row), with 4 to 8 bytes per arc instead of 32.

## Repository layout

| Path | Contents |
| :-- | :-- |
| [`Libraries/`](Libraries) | the four libraries, one header and one source file each |
| [`Algorithms/`](Algorithms) | `algos_non_values.c` (DFS, BFS, connectivity), `algos_values.c` (Dijkstra), `main.c` (demonstration) |
| [`Evaluation/`](Evaluation) | `check.c` (test), `bench.c` (measurements), `attack_path.c` (application), `results/` (measured values) |
| [`Report/`](Report) | the report, its figures, and in `source/` the LaTeX text and the programs that draw the figures |

The figures are drawn by a program that calls the library, so they show real results. To rebuild them and the report under Linux, you need `rsvg-convert`, LuaLaTeX with Biber, and two Python packages:

```bash
pip install fonttools uharfbuzz
python3 Report/source/figures.py
cd Report/source && latexmk -lualatex report.tex
```

## Author and licence

Saif Eddin Nairi. Project for the *Graphs and Algorithms* course, Research Master in Software Engineering.

The code and the figures are under the [MIT licence](LICENSE): anyone may reuse them, as long as the copyright notice stays with them. This licence does not cover:

- the text of the report, which may be read and cited (© Saif Eddin Nairi, all rights reserved);
- the original assignment, which comes from the course;
- the typefaces Crimson Pro and Atkinson Hyperlegible, under the [SIL Open Font License](Report/source/fonts);
- the icons, which come from Lucide, under the [ISC License](Report/source/icons).
