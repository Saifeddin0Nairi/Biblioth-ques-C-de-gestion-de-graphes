/* trace.c - runs the library on a graph and prints what it stores and returns.
 *
 * figures.py uses this program so that every figure shows real output.
 *
 * usage : trace [vertex to delete once the graph is loaded]
 * stdin : "n oriented source", then one "u v weight" line per arc
 * stdout: one "key: values" line per result
 */
#include <stdio.h>
#include <stdlib.h>

#include "GrapheListe.h"
#include "GrapheMatrice.h"
#include "GrapheValueListe.h"

void dfs_composantes_connexes(GrapheListe *g);
void bfs_distances(GrapheListe *g, int source, int *dist);
int  graphe_liste_est_connexe(GrapheListe *g);
int  graphe_liste_est_fortement_connexe(GrapheListe *g);
void dijkstra(GrapheValueListe *g, int source, int *dist, int *pred);

static void afficher(const char *cle, const int *t, int n) {
    printf("%s:", cle);
    for (int i = 0; i < n; ++i) printf(" %d", t[i]);
    printf("\n");
}

int main(int argc, char **argv) {
    int n, oriente, source, u, v, w;
    if (scanf("%d %d %d", &n, &oriente, &source) != 3 || n <= 0) return 1;
    GrapheListe *g = graphe_liste_creer(n, oriente);
    GrapheMatrice *m = graphe_matrice_creer(n, oriente);
    GrapheValueListe *gv = graphe_value_liste_creer(n, oriente);
    for (int i = 0; i < n; ++i) {
        graphe_liste_ajouter_sommet(g);
        graphe_matrice_ajouter_sommet(m);
        graphe_value_liste_ajouter_sommet(gv);
    }
    while (scanf("%d %d %d", &u, &v, &w) == 3) {
        graphe_liste_ajouter_arc(g, u, v);
        graphe_matrice_ajouter_arc(m, u, v);
        graphe_value_liste_ajouter_arc(gv, u, v, w);
    }
    if (argc > 1) {
        v = atoi(argv[1]);
        graphe_liste_supprimer_sommet(g, v);
        graphe_matrice_supprimer_sommet(m, v);
        graphe_value_liste_supprimer_sommet(gv, v);
        n = graphe_liste_ordre(g);
    }

    int *dist = malloc((size_t)n * sizeof *dist), *pred = malloc((size_t)n * sizeof *pred);
    if (!dist || !pred) return 1;
    for (int i = 0; i < n; ++i) {
        printf("list %d:", i);
        for (ArcValueListe *a = graphe_value_liste_voisins(gv, i); a; a = a->suivant)
            printf(" %d %d", a->dest, a->poids);
        printf("\nrow %d:", i);
        for (int j = 0; j < n; ++j) printf(" %d", graphe_matrice_existe_arc(m, i, j));
        printf("\n");
    }
    dfs_composantes_connexes(g);                     /* prints "Component k: ..." */
    bfs_distances(g, source, dist);
    afficher("bfs", dist, n);
    dijkstra(gv, source, dist, pred);
    afficher("dijkstra", dist, n);
    afficher("pred", pred, n);
    printf("connected: %d\n", graphe_liste_est_connexe(g));
    printf("strongly connected: %d\n", graphe_liste_est_fortement_connexe(g));

    free(dist);
    free(pred);
    graphe_liste_detruire(g);
    graphe_matrice_detruire(m);
    graphe_value_liste_detruire(gv);
    return 0;
}
