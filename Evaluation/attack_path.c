/* attack_path.c - case study of the report: cheapest attack path in a network.
 *
 * Vertices are machines, arcs are possible moves of an attacker, weights are
 * an estimated effort. The network and the efforts are illustrative: they do
 * not describe a real organisation.
 *
 * The program answers three questions with the library:
 *   1. which path costs the attacker the least effort (Dijkstra), and is it
 *      also the one with the fewest steps (BFS)?
 *   2. what changes if one move is forbidden (supprimer_arc)?
 *   3. what changes if one machine is isolated (supprimer_sommet)?
 */
#include <stdio.h>
#include <stdlib.h>

#include "GrapheListe.h"
#include "GrapheValueListe.h"

void bfs_distances(GrapheListe *g, int source, int *dist);
void dijkstra(GrapheValueListe *g, int source, int *dist, int *pred);

enum { ATTACKER, VPN, WEB, MAIL, WORKSTATION, HELPDESK, APP, FILES, DATABASE,
       BACKUP, JUMP, DC, NB };

static const char *nom[NB] = {
    "attacker", "VPN gateway", "web server", "mail server", "workstation",
    "helpdesk PC", "app server", "file server", "database", "backup server",
    "jump host", "domain controller" };

static const int arcs[][3] = {
    { ATTACKER, MAIL, 2 },     { ATTACKER, WEB, 5 },      { ATTACKER, VPN, 9 },
    { MAIL, WORKSTATION, 2 },  { VPN, WORKSTATION, 1 },   { VPN, JUMP, 6 },
    { WEB, APP, 3 },           { APP, DATABASE, 2 },      { DATABASE, BACKUP, 4 },
    { WORKSTATION, FILES, 2 }, { WORKSTATION, HELPDESK, 3 }, { FILES, BACKUP, 5 },
    { HELPDESK, JUMP, 3 },     { JUMP, DC, 2 },           { BACKUP, DC, 7 } };

static void chemin(const int *pred, int v) {
    if (pred[v] != -1) { chemin(pred, pred[v]); printf(" > "); }
    printf("%s", nom[v]);
}

static void analyser(GrapheValueListe *g, int cible, const char *titre) {
    int dist[NB], pred[NB], sauts = 0;
    dijkstra(g, ATTACKER, dist, pred);
    for (int v = cible; pred[v] != -1; v = pred[v]) sauts++;
    printf("%s\n  effort %d in %d steps: ", titre, dist[cible], sauts);
    chemin(pred, cible);
    printf("\n");
}

int main(void) {
    int sauts[NB];
    GrapheValueListe *g = graphe_value_liste_creer(NB, 1);
    GrapheListe *h = graphe_liste_creer(NB, 1);       /* same arcs, no weights */
    for (int i = 0; i < NB; ++i) {
        graphe_value_liste_ajouter_sommet(g);
        graphe_liste_ajouter_sommet(h);
    }
    for (size_t i = 0; i < sizeof arcs / sizeof *arcs; ++i) {
        graphe_value_liste_ajouter_arc(g, arcs[i][0], arcs[i][1], arcs[i][2]);
        graphe_liste_ajouter_arc(h, arcs[i][0], arcs[i][1]);
    }

    analyser(g, DC, "1. initial network");
    bfs_distances(h, ATTACKER, sauts);
    printf("  fewest steps (BFS): %d\n", sauts[DC]);

    graphe_value_liste_supprimer_arc(g, HELPDESK, JUMP);
    analyser(g, DC, "2. helpdesk PC can no longer reach the jump host");

    /* Deleting a vertex gives its index to the last vertex. The domain
       controller was the last one: it is now found at index JUMP. */
    graphe_value_liste_supprimer_sommet(g, JUMP);
    nom[JUMP] = nom[DC];
    analyser(g, JUMP, "3. jump host isolated");

    graphe_value_liste_detruire(g);
    graphe_liste_detruire(h);
    return 0;
}
