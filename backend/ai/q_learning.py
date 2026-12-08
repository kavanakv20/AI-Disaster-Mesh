import random
import math
import networkx as nx


def train_q_learning_route(
    G, source, destination, episodes=20000
):

    # =====================================================
    # 1. BUILD NETWORK USING ONLY ACTIVE NODES AND LINKS
    # =====================================================

    active_network = nx.Graph()

    for node in G.nodes():

        if G.nodes[node].get("status") == "active":
            active_network.add_node(node, **G.nodes[node])

    for u, v, data in G.edges(data=True):

        if (
            data.get("status") == "active"
            and u in active_network
            and v in active_network
        ):
            active_network.add_edge(u, v, **data)

    print("\nSELF-HEALING NETWORK ANALYSIS")
    print("-----------------------------")

    if source not in active_network or destination not in active_network:
        print("Source or destination is unavailable!")
        return None

    # =====================================================
    # 2. CHECK NETWORK CONNECTIVITY
    # =====================================================

    components = list(nx.connected_components(active_network))

    print("Initial connected components:", len(components))

    if nx.has_path(active_network, source, destination):

        print("Source and destination are already connected.")

    else:

        print("Source and destination are disconnected.")
        print("Searching for emergency relay connections...")

        # =================================================
        # 3. SIMULATED EMERGENCY RELAY RECOVERY
        # =================================================

        MAX_RELAY_RANGE = 0.30
        relay_count = 0

        def calculate_distance(u, v):

            x1 = G.nodes[u].get("x")
            y1 = G.nodes[u].get("y")
            x2 = G.nodes[v].get("x")
            y2 = G.nodes[v].get("y")

            if None in (x1, y1, x2, y2):
                return None

            return math.sqrt(
                (x1 - x2) ** 2 + (y1 - y2) ** 2
            )

        while not nx.has_path(active_network, source, destination):

            components = list(nx.connected_components(active_network))

            best_pair = None
            best_distance = float("inf")

            # Find the closest eligible nodes in separate components
            for i in range(len(components)):

                for j in range(i + 1, len(components)):

                    for u in components[i]:

                        for v in components[j]:

                            # Do not reconnect failed original links
                            if G.has_edge(u, v):
                                continue

                            distance = calculate_distance(u, v)

                            if distance is None:
                                continue

                            if (
                                distance <= MAX_RELAY_RANGE
                                and distance < best_distance
                            ):
                                best_distance = distance
                                best_pair = (u, v)

            # No relay connection is possible within the range
            if best_pair is None:

                print("No eligible relay connection found.")
                break

            u, v = best_pair

            # Simulate an emergency relay link
            relay_latency = 20 + best_distance * 100
            relay_packet_loss = 1 + best_distance * 5
            relay_bandwidth = 30

            G.add_edge(
                u,
                v,
                status="active",
                latency=relay_latency,
                packet_loss=relay_packet_loss,
                bandwidth=relay_bandwidth,
                link_type="emergency_relay"
            )

            active_network.add_edge(
                u,
                v,
                status="active",
                latency=relay_latency,
                packet_loss=relay_packet_loss,
                bandwidth=relay_bandwidth,
                link_type="emergency_relay"
            )

            relay_count += 1

            print(
                f"Relay {relay_count}: Node {u} <-> Node {v} "
                f"(distance: {best_distance:.3f})"
            )

        # ================================================
        # 4. CHECK CONNECTIVITY AFTER RELAY RECOVERY
        # ================================================

        print("\nRELAY RECOVERY SUMMARY")
        print("----------------------")
        print("Emergency relay links added:", relay_count)
        print(
            "Connected components after recovery:",
            nx.number_connected_components(active_network)
        )

        if not nx.has_path(active_network, source, destination):

            print("Self-healing could not establish a recovery route.")
            return None

        print("Source and destination are now connected!")

    # =====================================================
    # 5. CALCULATE LINK COST
    # =====================================================

    def link_cost(u, v):

        data = active_network[u][v]

        latency = data.get("latency", 10)
        packet_loss = data.get("packet_loss", 0)
        bandwidth = data.get("bandwidth", 100)

        return (
            latency / 50
            + packet_loss / 10
            + (100 - bandwidth) / 100
        )

    # =====================================================
    # 6. INITIALIZE Q-TABLE
    # =====================================================

    Q = {
        node: {
            neighbor: 0.0
            for neighbor in active_network.neighbors(node)
        }
        for node in active_network.nodes()
    }

    learning_rate = 0.1
    discount_factor = 0.95
    rng = random.Random(42)

    # Only nodes connected to the destination are trainable
    distances = nx.single_source_shortest_path_length(
        active_network,
        destination
    )

    def potential(node):
        return -2.0 * distances[node]

    reachable_nodes = [
        node for node in distances
        if node != destination
    ]

    # =====================================================
    # 7. TRAIN Q-LEARNING AGENT
    # =====================================================

    print("\nTRAINING Q-LEARNING AGENT...")
    print("Training episodes:", episodes)

    for episode in range(episodes):

        if rng.random() < 0.5:
            current = source
        else:
            current = rng.choice(reachable_nodes)

        epsilon = max(
            0.05,
            1.0 - 0.95 * (episode / episodes)
        )

        for step in range(len(active_network.nodes()) * 2):

            actions = list(Q[current].keys())

            if not actions:
                break

            if rng.random() < epsilon:
                next_node = rng.choice(actions)

            else:
                next_node = max(
                    actions,
                    key=lambda n: Q[current][n]
                )

            cost = link_cost(current, next_node)

            if next_node == destination:
                base_reward = 100 - cost
            else:
                base_reward = -cost

            shaped_reward = (
                base_reward
                + discount_factor * potential(next_node)
                - potential(current)
            )

            if next_node == destination:
                future_value = 0
            else:
                future_value = max(
                    Q[next_node].values()
                ) if Q[next_node] else 0

            old_value = Q[current][next_node]

            Q[current][next_node] = old_value + learning_rate * (
                shaped_reward
                + discount_factor * future_value
                - old_value
            )

            if next_node == destination:
                break

            current = next_node

    # =====================================================
    # 8. EXTRACT ROUTE FROM Q-TABLE
    # =====================================================

    q_route = [source]
    current = source
    visited = {source}

    for step in range(len(active_network.nodes())):

        if current == destination:
            break

        actions = [
            neighbor
            for neighbor in Q[current]
            if neighbor not in visited
        ]

        if not actions:
            q_route = None
            break

        next_node = max(
            actions,
            key=lambda n: Q[current][n]
        )

        q_route.append(next_node)
        visited.add(next_node)
        current = next_node

    # =====================================================
    # 9. CALCULATE ROUTE COST
    # =====================================================

    def route_cost(route):

        if not route:
            return float("inf")

        return sum(
            link_cost(u, v)
            for u, v in zip(route, route[1:])
        )

    # =====================================================
    # 10. DIJKSTRA SAFETY BENCHMARK
    # =====================================================

    for u, v in active_network.edges():

        active_network[u][v]["weight"] = link_cost(u, v)

    dijkstra_route = nx.shortest_path(
        active_network,
        source=source,
        target=destination,
        weight="weight"
    )

    dijkstra_cost = route_cost(dijkstra_route)

    # =====================================================
    # 11. VALIDATE Q-LEARNING ROUTE
    # =====================================================

    valid_route = (
        q_route is not None
        and q_route[-1] == destination
        and all(
            active_network.has_edge(u, v)
            for u, v in zip(q_route, q_route[1:])
        )
    )

    if not valid_route:

        print("\nQ-Learning route invalid.")
        print("Activating Dijkstra fallback.")

        selected_route = dijkstra_route
        method = "Dijkstra fallback"

    else:

        q_cost = route_cost(q_route)

        print("\nQ-LEARNING CANDIDATE")
        print("--------------------")
        print("Route:", q_route)
        print("Cost:", round(q_cost, 2))

        if q_cost <= dijkstra_cost + 0.001:

            selected_route = q_route
            method = "Q-Learning"

        else:

            print("Q-Learning route has a higher cost.")
            print("Activating Dijkstra safety fallback.")

            selected_route = dijkstra_route
            method = "Dijkstra quality fallback"

    # =====================================================
    # 12. DISPLAY FINAL RECOVERY RESULT
    # =====================================================

    print("\nFINAL RECOVERY ROUTE")
    print("--------------------")
    print("Routing method:", method)
    print("Training episodes:", episodes)
    print("Source:", source)
    print("Destination:", destination)
    print("Selected route:", selected_route)
    print("Number of hops:", len(selected_route) - 1)
    print("Selected route cost:", round(route_cost(selected_route), 2))
    print("Dijkstra benchmark cost:", round(dijkstra_cost, 2))

    return selected_route