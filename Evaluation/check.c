/* check.c - differential test of the four graph libraries and the algorithms.
 *
 * Part 1. The four libraries receive the same random sequence of operations.
 *         After every operation each observable value (order, arcs, degrees,
 *         weights) is compared with an independent reference model.
 * Part 2. BFS, connectivity, DFS components and Dijkstra are compared with
 *         reference implementations (Floyd-Warshall, union-find) on random graphs.
 *
 * Exit status: 0 if every comparison agrees, 1 otherwise.
 */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <io.h>
#define dup    _dup
#define dup2   _dup2
#define close  _close
#define fileno _fileno
#else
#include <unistd.h>
#endif

#include "GrapheMatrice.h"
#include "GrapheListe.h"
#include "GrapheValueMatrice.h"
#include "GrapheValueListe.h"

void dfs_composantes_connexes(GrapheListe *g);
void bfs_distances(GrapheListe *g, int source, int *dist);
int  graphe_liste_est_connexe(GrapheListe *g);
int  graphe_liste_est_fortement_connexe(GrapheListe *g);
void dijkstra(GrapheValueListe *g, int source, int *dist, int *pred);

#define NMAX 24
#define INF  1000000000

static long nb_checks = 0;
static long nb_failures = 0;

#define CHECK(cond, ...) do {                                   \
        nb_checks++;                                            \
        if (!(cond)) {                                          \
            if (nb_failures++ < 8) {                            \
                printf("  FAIL  "); printf(__VA_ARGS__);        \
                printf("\n");                                   \
            }                                                   \
        }                                                       \
    } while (0)

/* xorshift: same sequence on every platform, unlike rand() */
static unsigned rng_state = 1;
static int alea(int n) {
    rng_state ^= rng_state << 13;
    rng_state ^= rng_state >> 17;
    rng_state ^= rng_state << 5;
    return (int)(rng_state % (unsigned)n);
}

/* ---------- Part 1: the four libraries in lock-step ---------- */

typedef struct {
    GrapheMatrice      *m;
    GrapheListe        *l;
    GrapheValueMatrice *vm;
    GrapheValueListe   *vl;
    int n, oriente;
    int w[NMAX][NMAX];          /* reference model: 0 = no arc, >0 = weight */
} Banc;

static void comparer(Banc *b, const char *op) {
    CHECK(graphe_matrice_ordre(b->m) == b->n, "%s: GrapheMatrice order", op);
    CHECK(graphe_liste_ordre(b->l) == b->n, "%s: GrapheListe order", op);
    CHECK(graphe_value_matrice_ordre(b->vm) == b->n, "%s: GrapheValueMatrice order", op);
    CHECK(graphe_value_liste_ordre(b->vl) == b->n, "%s: GrapheValueListe order", op);

    for (int u = 0; u < b->n; ++u) {
        int sortant = 0, entrant = 0;
        for (int v = 0; v < b->n; ++v) {
            int w = b->w[u][v], p = 0;
            sortant += w > 0;
            entrant += b->w[v][u] > 0;
            CHECK(graphe_matrice_existe_arc(b->m, u, v) == (w > 0), "%s: GrapheMatrice arc %d-%d", op, u, v);
            CHECK(graphe_liste_existe_arc(b->l, u, v) == (w > 0), "%s: GrapheListe arc %d-%d", op, u, v);
            CHECK(graphe_value_matrice_obtenir_poids(b->vm, u, v) == w, "%s: GrapheValueMatrice weight %d-%d", op, u, v);
            graphe_value_liste_obtenir_poids(b->vl, u, v, &p);
            CHECK(p == w, "%s: GrapheValueListe weight %d-%d is %d, expected %d (%s graph)",
                  op, u, v, p, w, b->oriente ? "directed" : "undirected");
        }
        CHECK(graphe_matrice_degre_sortant(b->m, u) == sortant, "%s: GrapheMatrice out-degree", op);
        CHECK(graphe_liste_degre_sortant(b->l, u) == sortant, "%s: GrapheListe out-degree", op);
        CHECK(graphe_value_matrice_degre_sortant(b->vm, u) == sortant, "%s: GrapheValueMatrice out-degree", op);
        CHECK(graphe_value_liste_degre_sortant(b->vl, u) == sortant, "%s: GrapheValueListe out-degree", op);
        CHECK(graphe_matrice_degre_entrant(b->m, u) == entrant, "%s: GrapheMatrice in-degree", op);
        CHECK(graphe_liste_degre_entrant(b->l, u) == entrant, "%s: GrapheListe in-degree", op);
        CHECK(graphe_value_matrice_degre_entrant(b->vm, u) == entrant, "%s: GrapheValueMatrice in-degree", op);
        CHECK(graphe_value_liste_degre_entrant(b->vl, u) == entrant, "%s: GrapheValueListe in-degree", op);
    }
}

static void sequence_aleatoire(unsigned graine, int oriente, int nb_ops) {
    Banc b;
    memset(&b, 0, sizeof b);
    rng_state = graine * 2654435761u + 1u;
    b.oriente = oriente;
    b.m  = graphe_matrice_creer(1, oriente);        /* capacity 1: forces resizing */
    b.l  = graphe_liste_creer(1, oriente);
    b.vm = graphe_value_matrice_creer(1, oriente);
    b.vl = graphe_value_liste_creer(1, oriente);

    for (int k = 0; k < nb_ops; ++k) {
        int r = alea(100);
        const char *op = "";
        if (b.n == 0 || (r < 22 && b.n < NMAX)) {
            op = "ajouter_sommet";
            CHECK(graphe_matrice_ajouter_sommet(b.m) == b.n, "%s index", op);
            CHECK(graphe_liste_ajouter_sommet(b.l) == b.n, "%s index", op);
            CHECK(graphe_value_matrice_ajouter_sommet(b.vm) == b.n, "%s index", op);
            CHECK(graphe_value_liste_ajouter_sommet(b.vl) == b.n, "%s index", op);
            for (int i = 0; i <= b.n; ++i) b.w[b.n][i] = b.w[i][b.n] = 0;
            b.n++;
        } else if (r < 30) {
            op = "supprimer_sommet";
            int v = alea(b.n), last = b.n - 1;
            graphe_matrice_supprimer_sommet(b.m, v);
            graphe_liste_supprimer_sommet(b.l, v);
            graphe_value_matrice_supprimer_sommet(b.vm, v);
            graphe_value_liste_supprimer_sommet(b.vl, v);
            /* the last vertex takes the freed index */
            for (int i = 0; i < b.n; ++i) b.w[v][i] = b.w[last][i];
            for (int i = 0; i < b.n; ++i) b.w[i][v] = b.w[i][last];
            for (int i = 0; i < b.n; ++i) b.w[last][i] = b.w[i][last] = 0;
            b.n--;
        } else {
            int u = alea(b.n), v = alea(b.n), p = 1 + alea(50);
            if (u == v) continue;                    /* loops and parallel arcs: see below */
            if (r < 72) {
                op = "ajouter_arc";
                if (b.w[u][v]) continue;
                graphe_matrice_ajouter_arc(b.m, u, v);
                graphe_liste_ajouter_arc(b.l, u, v);
                graphe_value_matrice_ajouter_arc(b.vm, u, v, p);
                graphe_value_liste_ajouter_arc(b.vl, u, v, p);
                b.w[u][v] = p;
                if (!oriente) b.w[v][u] = p;
            } else if (r < 86) {
                op = "supprimer_arc";
                graphe_matrice_supprimer_arc(b.m, u, v);
                graphe_liste_supprimer_arc(b.l, u, v);
                graphe_value_matrice_supprimer_arc(b.vm, u, v);
                graphe_value_liste_supprimer_arc(b.vl, u, v);
                b.w[u][v] = 0;
                if (!oriente) b.w[v][u] = 0;
            } else {
                op = "modifier_poids";
                if (!b.w[u][v]) continue;
                graphe_value_matrice_modifier_poids(b.vm, u, v, p);
                graphe_value_liste_modifier_poids(b.vl, u, v, p);
                b.w[u][v] = p;
                if (!oriente) b.w[v][u] = p;
            }
        }
        comparer(&b, op);
    }
    graphe_matrice_detruire(b.m);
    graphe_liste_detruire(b.l);
    graphe_value_matrice_detruire(b.vm);
    graphe_value_liste_detruire(b.vl);
}

/* ---------- Part 2: algorithms against reference implementations ---------- */

static int compter_composantes_dfs(GrapheListe *g) {
    /* the DFS prints its result: send stdout to a temporary file and count lines */
    const char *nom = "check_dfs.tmp";
    char ligne[4096];
    int c = 0;
    FILE *tmp = fopen(nom, "w+");
    if (!tmp) return -1;
    fflush(stdout);
    int sauve = dup(fileno(stdout));
    dup2(fileno(tmp), fileno(stdout));
    dfs_composantes_connexes(g);
    fflush(stdout);
    dup2(sauve, fileno(stdout));
    close(sauve);
    rewind(tmp);
    while (fgets(ligne, sizeof ligne, tmp)) c += strncmp(ligne, "Component", 9) == 0;
    fclose(tmp);
    remove(nom);
    return c;
}

static int racine(int *p, int x) { while (p[x] != x) x = p[x]; return x; }

static void algorithmes(unsigned graine, int oriente) {
    static int d1[NMAX][NMAX], dw[NMAX][NMAX];
    int dist[NMAX], pred[NMAX], uf[NMAX];
    rng_state = graine * 2246822519u + 7u;
    int n = 1 + alea(NMAX), densite = 2 + alea(40);

    GrapheListe *g = graphe_liste_creer(n, oriente);
    GrapheValueListe *gv = graphe_value_liste_creer(n, oriente);
    for (int i = 0; i < n; ++i) {
        graphe_liste_ajouter_sommet(g);
        graphe_value_liste_ajouter_sommet(gv);
        uf[i] = i;
        for (int j = 0; j < n; ++j) d1[i][j] = dw[i][j] = i == j ? 0 : INF;
    }
    for (int u = 0; u < n; ++u)
        for (int v = oriente ? 0 : u + 1; v < n; ++v) {
            if (u == v || alea(100) >= densite) continue;
            int p = 1 + alea(20);
            graphe_liste_ajouter_arc(g, u, v);
            graphe_value_liste_ajouter_arc(gv, u, v, p);
            d1[u][v] = 1; dw[u][v] = p;
            if (!oriente) { d1[v][u] = 1; dw[v][u] = p; }
            uf[racine(uf, u)] = racine(uf, v);
        }
    /* Floyd-Warshall */
    for (int k = 0; k < n; ++k)
        for (int i = 0; i < n; ++i)
            for (int j = 0; j < n; ++j) {
                if (d1[i][k] + d1[k][j] < d1[i][j]) d1[i][j] = d1[i][k] + d1[k][j];
                if (dw[i][k] + dw[k][j] < dw[i][j]) dw[i][j] = dw[i][k] + dw[k][j];
            }

    int tous = 1;
    for (int s = 0; s < n; ++s) {
        bfs_distances(g, s, dist);
        for (int v = 0; v < n; ++v) {
            CHECK(dist[v] == (d1[s][v] >= INF ? -1 : d1[s][v]), "bfs %d->%d", s, v);
            if (d1[s][v] >= INF) tous = 0;
        }
        dijkstra(gv, s, dist, pred);
        for (int v = 0; v < n; ++v) {
            CHECK(dist[v] == (dw[s][v] >= INF ? INF : dw[s][v]), "dijkstra %d->%d", s, v);
            if (v != s && dist[v] < INF) {          /* pred[] must describe a tight arc */
                int p = 0, ok = graphe_value_liste_obtenir_poids(gv, pred[v], v, &p);
                CHECK(ok && dist[pred[v]] + p == dist[v], "dijkstra predecessor of %d", v);
            }
        }
    }
    if (oriente) {
        CHECK(graphe_liste_est_fortement_connexe(g) == tous, "strong connectivity");
    } else {
        int comp = 0;
        for (int i = 0; i < n; ++i) comp += racine(uf, i) == i;
        CHECK(graphe_liste_est_connexe(g) == (comp == 1), "connectivity");
        CHECK(compter_composantes_dfs(g) == comp, "number of DFS components");
    }
    graphe_liste_detruire(g);
    graphe_value_liste_detruire(gv);
}

int main(void) {
    long c0, f0;
    for (int oriente = 1; oriente >= 0; --oriente) {
        c0 = nb_checks; f0 = nb_failures;
        for (unsigned s = 1; s <= 200; ++s) sequence_aleatoire(s, oriente, 300);
        printf("libraries,  %-10s %10ld checks  %ld failures\n",
               oriente ? "directed" : "undirected", nb_checks - c0, nb_failures - f0);
    }
    for (int oriente = 1; oriente >= 0; --oriente) {
        c0 = nb_checks; f0 = nb_failures;
        for (unsigned s = 1; s <= 1000; ++s) algorithmes(s, oriente);
        printf("algorithms, %-10s %10ld checks  %ld failures\n",
               oriente ? "directed" : "undirected", nb_checks - c0, nb_failures - f0);
    }
    printf("total %33ld checks  %ld failures\n", nb_checks, nb_failures);
    return nb_failures ? 1 : 0;
}
