
import networkx as nx


def find_recovery_route(G, source, destination):

    # Create a new graph containing only active nodes
    active_network = nx.Graph()

    for node in G.nodes():
        if G.nodes[node]["status"] == "active":
            active_network.add_node(node)

    # Add only healthy communication links
    for u, v in G.edges():

        if G.edges[u, v]["status"] == "active":
            if (
                G.nodes[u]["status"] == "active"
                and G.nodes[v]["status"] == "active"
            ):
                active_network.add_edge(
                    u,
                    v,
                    latency=G.edges[u, v]["latency"]
                )

    # Check whether source and destination are available
    if (
        source not in active_network
        or destination not in active_network
    ):
        print("Source or destination node has failed!")
        return None

    # Find an alternate route
    try:
        route = nx.shortest_path(
            active_network,
            source=source,
            target=destination,
            weight="latency"
        )

        print("\nSELF-HEALING SUCCESSFUL")
        print("----------------------")
        print("Source:", source)
        print("Destination:", destination)
        print("New Recovery Route:", route)
        print("Number of Hops:", len(route) - 1)

        return route

    except nx.NetworkXNoPath:
        print("\nNo alternate route is available!")
        return None
