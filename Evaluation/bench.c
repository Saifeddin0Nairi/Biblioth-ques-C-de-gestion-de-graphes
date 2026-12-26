/* bench.c - measurements used in the report.
 *
 *   bench memoire      heap bytes of GrapheListe and GrapheMatrice vs density
 *   bench parcours     BFS and Dijkstra running time vs number of vertices
 *   bench requetes     cost of an arc test, an in-degree and a neighbour scan
 *   bench localite     BFS on one graph, arcs inserted in random or grouped order
 *
 * Output is CSV on stdout. Times are CPU times (elapsed times on Windows): each
 * value is the median of nine samples, each sample repeating the operation for
 * at least 20 ms. "memoire" works under Linux only.
 * Graphs are random directed graphs built from a fixed seed.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#if defined(__GLIBC__) && (__GLIBC__ > 2 || __GLIBC_MINOR__ >= 33)
#include <malloc.h>
#define MEMOIRE_DISPONIBLE 1
#else
#define MEMOIRE_DISPONIBLE 0
#endif

#include "GrapheMatrice.h"
#include "GrapheListe.h"
#include "GrapheValueListe.h"

void bfs_distances(GrapheListe *g, int source, int *dist);
void dijkstra(GrapheValueListe *g, int source, int *dist, int *pred);

typedef struct { int u, v; } Arc;

static unsigned long long rng_state = 88172645463325252ULL;
static int alea(int n) {
    rng_state ^= rng_state << 13;
    rng_state ^= rng_state >> 7;
    rng_state ^= rng_state << 17;
    return (int)((rng_state >> 16) % (unsigned)n);
}

static double seconde(void) { return (double)clock() / CLOCKS_PER_SEC; }

static int cmp_double(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static int cmp_source(const void *a, const void *b) {
    return ((const Arc *)a)->u - ((const Arc *)b)->u;
}

static void *allouer(size_t n, size_t taille) {
    void *p = malloc(n * taille);
    if (!p) { fprintf(stderr, "out of memory\n"); exit(1); }
    return p;
}

#define ECHANTILLONS 9
#define DUREE_MIN    0.02

/* Median time, in nanoseconds, of one execution of CODE. */
#define MESURER(resultat, CODE) do {                                        \
        double t_[ECHANTILLONS];                                            \
        for (int e_ = 0; e_ < ECHANTILLONS; ++e_) {                         \
            long rep_ = 0;                                                  \
            double t0_ = seconde(), t1_;                                    \
            do { CODE; rep_++; t1_ = seconde(); } while (t1_ - t0_ < DUREE_MIN); \
            t_[e_] = (t1_ - t0_) * 1e9 / (double)rep_;                      \
        }                                                                   \
        qsort(t_, ECHANTILLONS, sizeof(double), cmp_double);                \
        (resultat) = t_[ECHANTILLONS / 2];                                  \
    } while (0)

static GrapheListe *liste_vide(int n) {
    GrapheListe *g = graphe_liste_creer(n, 1);
    for (int i = 0; i < n; ++i) graphe_liste_ajouter_sommet(g);
    return g;
}

static GrapheMatrice *matrice_vide(int n) {
    GrapheMatrice *g = graphe_matrice_creer(n, 1);
    for (int i = 0; i < n; ++i) graphe_matrice_ajouter_sommet(g);
    return g;
}

/* ---------- memory: list and matrix, 1000 vertices, growing density ---------- */

#if MEMOIRE_DISPONIBLE
/* heap bytes in use, allocator overhead included */
static size_t octets(void) {
    struct mallinfo2 m = mallinfo2();
    return m.uordblks + m.hblkhd;
}

static int memoire(void) {
    static const double densites[] = {
        0.002, 0.005, 0.01, 0.02, 0.05, 0.08, 0.10, 0.125, 0.15, 0.20, 0.30, 0.50, 0.75, 1.0 };
    const int n = 1000;
    printf("sommets,densite,arcs,octets_liste,octets_matrice\n");
    for (size_t k = 0; k < sizeof densites / sizeof *densites; ++k) {
        long arcs = 0;
        size_t base = octets();
        GrapheListe *l = liste_vide(n);
        for (int u = 0; u < n; ++u)
            for (int v = 0; v < n; ++v)
                if (alea(1000000) < densites[k] * 1000000) { graphe_liste_ajouter_arc(l, u, v); arcs++; }
        size_t liste = octets() - base;
        graphe_liste_detruire(l);

        base = octets();
        GrapheMatrice *m = matrice_vide(n);
        size_t matrice = octets() - base;
        graphe_matrice_detruire(m);
        printf("%d,%.3f,%ld,%zu,%zu\n", n, densites[k], arcs, liste, matrice);
    }
    return 0;
}
#else
static int memoire(void) {
    fprintf(stderr, "memoire: works under Linux only (mallinfo2, glibc 2.33 or later)\n");
    return 1;
}
#endif

/* ---------- BFS and Dijkstra, average out-degree 8 ---------- */

static int parcours(void) {
    static const int tailles[] = { 1000, 2000, 4000, 8000, 16000, 32000 };
    printf("sommets,arcs,bfs_us,dijkstra_us\n");
    for (size_t k = 0; k < sizeof tailles / sizeof *tailles; ++k) {
        int n = tailles[k], arcs = 8 * n;
        GrapheListe *g = liste_vide(n);
        GrapheValueListe *gv = graphe_value_liste_creer(n, 1);
        for (int i = 0; i < n; ++i) graphe_value_liste_ajouter_sommet(gv);
        for (int a = 0; a < arcs; ++a) {
            int u = alea(n), v = alea(n);
            graphe_liste_ajouter_arc(g, u, v);
            graphe_value_liste_ajouter_arc(gv, u, v, 1 + alea(100));
        }
        int *dist = allouer((size_t)n, sizeof *dist), *pred = allouer((size_t)n, sizeof *pred);
        double bfs, dij;
        MESURER(bfs, bfs_distances(g, 0, dist));
        MESURER(dij, dijkstra(gv, 0, dist, pred));
        printf("%d,%d,%.1f,%.1f\n", n, arcs, bfs / 1e3, dij / 1e3);
        fflush(stdout);
        free(dist);
        free(pred);
        graphe_liste_detruire(g);
        graphe_value_liste_detruire(gv);
    }
    return 0;
}

/* ---------- elementary queries, 2000 vertices ---------- */

#define PAIRES 4096

static int requetes(void) {
    static const int degres[] = { 4, 16, 64, 256, 1000 };
    static int pu[PAIRES], pv[PAIRES];
    const int n = 2000;
    volatile long puits = 0;
    printf("sommets,degre_moyen,operation,ns_liste,ns_matrice\n");
    for (size_t k = 0; k < sizeof degres / sizeof *degres; ++k) {
        GrapheListe *l = liste_vide(n);
        GrapheMatrice *m = matrice_vide(n);
        for (int u = 0; u < n; ++u)
            for (int v = 0; v < n; ++v)
                if (alea(n) < degres[k]) { graphe_liste_ajouter_arc(l, u, v); graphe_matrice_ajouter_arc(m, u, v); }
        for (int i = 0; i < PAIRES; ++i) { pu[i] = alea(n); pv[i] = alea(n); }
        double tl, tm;

        MESURER(tl, for (int i = 0; i < PAIRES; ++i) puits += graphe_liste_existe_arc(l, pu[i], pv[i]));
        MESURER(tm, for (int i = 0; i < PAIRES; ++i) puits += graphe_matrice_existe_arc(m, pu[i], pv[i]));
        printf("%d,%d,existe_arc,%.1f,%.1f\n", n, degres[k], tl / PAIRES, tm / PAIRES);

        MESURER(tl, for (int i = 0; i < 16; ++i) puits += graphe_liste_degre_entrant(l, pu[i]));
        MESURER(tm, for (int i = 0; i < 16; ++i) puits += graphe_matrice_degre_entrant(m, pu[i]));
        printf("%d,%d,degre_entrant,%.1f,%.1f\n", n, degres[k], tl / 16, tm / 16);

        /* degre_sortant visits every neighbour of a vertex: list walk or row scan */
        MESURER(tl, for (int i = 0; i < 256; ++i) puits += graphe_liste_degre_sortant(l, pu[i]));
        MESURER(tm, for (int i = 0; i < 256; ++i) puits += graphe_matrice_degre_sortant(m, pu[i]));
        printf("%d,%d,degre_sortant,%.1f,%.1f\n", n, degres[k], tl / 256, tm / 256);
        fflush(stdout);
        graphe_liste_detruire(l);
        graphe_matrice_detruire(m);
    }
    (void)puits;
    return 0;
}

/* ---------- effect of the insertion order on one and the same graph ---------- */

static int localite(void) {
    static const int tailles[] = { 1000, 2000, 4000, 8000, 16000, 32000 };
    printf("sommets,arcs,ns_par_arc_aleatoire,ns_par_arc_groupe,memes_distances\n");
    for (size_t k = 0; k < sizeof tailles / sizeof *tailles; ++k) {
        int n = tailles[k], arcs = 8 * n, *dist[2], memes = 1;
        double t[2];
        Arc *a = allouer((size_t)arcs, sizeof *a);
        for (int i = 0; i < arcs; ++i) { a[i].u = alea(n); a[i].v = alea(n); }
        for (int ordre = 0; ordre < 2; ++ordre) {
            if (ordre == 1) qsort(a, (size_t)arcs, sizeof *a, cmp_source);
            GrapheListe *g = liste_vide(n);
            for (int i = 0; i < arcs; ++i) graphe_liste_ajouter_arc(g, a[i].u, a[i].v);
            dist[ordre] = allouer((size_t)n, sizeof(int));
            MESURER(t[ordre], bfs_distances(g, 0, dist[ordre]));
            graphe_liste_detruire(g);
        }
        for (int i = 0; i < n; ++i) memes &= dist[0][i] == dist[1][i];
        printf("%d,%d,%.2f,%.2f,%s\n", n, arcs, t[0] / arcs, t[1] / arcs, memes ? "oui" : "non");
        fflush(stdout);
        free(dist[0]);
        free(dist[1]);
        free(a);
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "memoire"))  return memoire();
    if (argc == 2 && !strcmp(argv[1], "parcours")) return parcours();
    if (argc == 2 && !strcmp(argv[1], "requetes")) return requetes();
    if (argc == 2 && !strcmp(argv[1], "localite")) return localite();
    fprintf(stderr, "usage: %s memoire | parcours | requetes | localite\n", argv[0]);
    return 2;
}
