
import random
import math


def simulate_earthquake(G, severity="medium"):
    """
    Simulate earthquake damage to the virtual network.
    """

    damage_levels = {
        "low": 3,
        "medium": 8,
        "high": 15
    }

    failed_count = damage_levels[severity]

    nodes = list(G.nodes())

    failed_nodes = random.sample(
        nodes,
        min(failed_count, len(nodes))
    )

    # Mark selected nodes as failed
    for node in failed_nodes:
        G.nodes[node]["status"] = "failed"

    # Disable links connected to failed nodes
    for u, v in G.edges():
        if (
            G.nodes[u]["status"] == "failed"
            or G.nodes[v]["status"] == "failed"
        ):
            G.edges[u, v]["status"] = "failed"

    print("\nEARTHQUAKE SIMULATION")
    print("---------------------")
    print("Severity:", severity.upper())
    print("Failed Nodes:", failed_nodes)
    print("Total Failed Nodes:", len(failed_nodes))

    active_nodes = [
        node for node in G.nodes()
        if G.nodes[node]["status"] == "active"
    ]

    print("Remaining Active Nodes:", len(active_nodes))

    return failed_nodes


def simulate_flood(G, severity="medium"):
    """
    Simulate flood damage to a geographical zone
    in the virtual mesh network.
    """

    # Flood radius depends on severity
    flood_levels = {
        "low": 0.15,
        "medium": 0.20,
        "high": 0.35
    }

    if severity not in flood_levels:
        raise ValueError("Severity must be low, medium, or high.")

    flood_radius = flood_levels[severity]

    # Fixed random seed gives consistent virtual positions
    rng = random.Random(42)

    # Assign virtual geographical positions to nodes
    for node in G.nodes():

        if "x" not in G.nodes[node] or "y" not in G.nodes[node]:
            G.nodes[node]["x"] = rng.uniform(0, 1)
            G.nodes[node]["y"] = rng.uniform(0, 1)

    # Centre of the simulated flood zone
    flood_x = 0.5
    flood_y = 0.5

    failed_nodes = []

    # Identify nodes inside the flood zone
    for node in G.nodes():

        x = G.nodes[node]["x"]
        y = G.nodes[node]["y"]

        distance = math.sqrt(
            (x - flood_x) ** 2
            + (y - flood_y) ** 2
        )

        if (
            distance <= flood_radius
            and G.nodes[node]["status"] == "active"
        ):

            G.nodes[node]["status"] = "failed"
            failed_nodes.append(node)

    # Disable links connected to failed nodes
    # Also disable links whose midpoint lies inside the flood zone
    failed_links = []

    for u, v in G.edges():

        midpoint_x = (
            G.nodes[u]["x"] + G.nodes[v]["x"]
        ) / 2

        midpoint_y = (
            G.nodes[u]["y"] + G.nodes[v]["y"]
        ) / 2

        midpoint_distance = math.sqrt(
            (midpoint_x - flood_x) ** 2
            + (midpoint_y - flood_y) ** 2
        )

        if (
            G.nodes[u]["status"] == "failed"
            or G.nodes[v]["status"] == "failed"
            or midpoint_distance <= flood_radius
        ):

            G.edges[u, v]["status"] = "failed"
            failed_links.append((u, v))

    active_nodes = [
        node for node in G.nodes()
        if G.nodes[node]["status"] == "active"
    ]

    active_links = [
        (u, v) for u, v in G.edges()
        if G.edges[u, v]["status"] == "active"
    ]

    print("\nFLOOD SIMULATION")
    print("----------------")
    print("Severity:", severity.upper())
    print("Flood Zone Centre:", (flood_x, flood_y))
    print("Flood Radius:", flood_radius)
    print("Failed Nodes:", failed_nodes)
    print("Total Failed Nodes:", len(failed_nodes))
    print("Failed Links:", len(failed_links))
    print("Remaining Active Nodes:", len(active_nodes))
    print("Remaining Active Links:", len(active_links))

    return failed_nodes, failed_links


def simulate_congestion(G, severity="medium"):
    """
    Simulate network congestion by degrading communication links.
    Nodes remain active, but link quality decreases.
    """

    congestion_levels = {
        "low": {
            "affected_ratio": 0.20,
            "latency_factor": 1.5,
            "loss_increase": 2,
            "bandwidth_factor": 0.75
        },
        "medium": {
            "affected_ratio": 0.35,
            "latency_factor": 2.5,
            "loss_increase": 5,
            "bandwidth_factor": 0.50
        },
        "high": {
            "affected_ratio": 0.50,
            "latency_factor": 4.0,
            "loss_increase": 10,
            "bandwidth_factor": 0.25
        }
    }

    if severity not in congestion_levels:
        raise ValueError("Severity must be low, medium, or high.")

    settings = congestion_levels[severity]

    # Select only currently active links
    active_links = [
        (u, v) for u, v in G.edges()
        if (
            G.edges[u, v]["status"] == "active"
            and G.nodes[u]["status"] == "active"
            and G.nodes[v]["status"] == "active"
        )
    ]

    rng = random.Random(123)

    affected_count = int(
        len(active_links) * settings["affected_ratio"]
    )

    congested_links = rng.sample(
        active_links,
        min(affected_count, len(active_links))
    )

    # Degrade the selected communication links
    for u, v in congested_links:

        data = G.edges[u, v]

        data["latency"] = min(
            1000,
            round(data["latency"] * settings["latency_factor"], 2)
        )

        data["packet_loss"] = min(
            100,
            round(
                data["packet_loss"] + settings["loss_increase"],
                2
            )
        )

        data["bandwidth"] = max(
            0,
            round(
                data["bandwidth"] * settings["bandwidth_factor"],
                2
            )
        )

    print("\nNETWORK CONGESTION SIMULATION")
    print("-----------------------------")
    print("Severity:", severity.upper())
    print("Total Active Links:", len(active_links))
    print("Congested Links:", len(congested_links))
    print("Unaffected Links:", len(active_links) - len(congested_links))
    print("Failed Nodes Due to Congestion: 0")

    return congested_links


def simulate_combined_disaster(G, severity="medium"):
    """
    Apply earthquake, flood and network congestion
    to the same virtual mesh network.
    """

    print("\n" + "=" * 45)
    print("COMBINED DISASTER SIMULATION")
    print("=" * 45)

    # 1. Earthquake damage
    earthquake_failed_nodes = simulate_earthquake(
        G,
        severity=severity
    )

    # 2. Flood damage
    flood_failed_nodes, flood_failed_links = simulate_flood(
        G,
        severity=severity
    )

    # 3. Network congestion
    congested_links = simulate_congestion(
        G,
        severity=severity
    )

    # 4. Calculate final network status
    active_nodes = [
        node for node in G.nodes()
        if G.nodes[node]["status"] == "active"
    ]

    failed_nodes = [
        node for node in G.nodes()
        if G.nodes[node]["status"] == "failed"
    ]

    active_links = [
        (u, v) for u, v in G.edges()
        if G.edges[u, v]["status"] == "active"
    ]

    failed_links = [
        (u, v) for u, v in G.edges()
        if G.edges[u, v]["status"] == "failed"
    ]

    # 5. Display combined disaster summary
    print("\nCOMBINED DISASTER SUMMARY")
    print("-------------------------")
    print("Earthquake affected nodes:", len(earthquake_failed_nodes))
    print("Flood affected nodes:", len(flood_failed_nodes))
    print("Total unique failed nodes:", len(failed_nodes))
    print("Total failed links:", len(failed_links))
    print("Congested links:", len(congested_links))
    print("Remaining active nodes:", len(active_nodes))
    print("Remaining active links:", len(active_links))

    print("\nFINAL NETWORK CONDITION")
    print("-----------------------")
    print("Total Nodes:", G.number_of_nodes())
    print("Total Links:", G.number_of_edges())
    print("Active Nodes:", len(active_nodes))
    print("Failed Nodes:", len(failed_nodes))
    print("Active Links:", len(active_links))
    print("Failed Links:", len(failed_links))

    return {
        "earthquake_failed_nodes": earthquake_failed_nodes,
        "flood_failed_nodes": flood_failed_nodes,
        "failed_nodes": failed_nodes,
        "failed_links": failed_links,
        "congested_links": congested_links,
        "active_nodes": active_nodes,
        "active_links": active_links
    }
