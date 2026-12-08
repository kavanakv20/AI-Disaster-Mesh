import random
import time
import networkx as nx
import matplotlib.pyplot as plt
import numpy as np

from ai.fault_detector import train_fault_detector, detect_node_status
from disaster.disaster_simulation import simulate_combined_disaster
from ai.q_learning import train_q_learning_route


# =====================================================
# 1. NETWORK CONFIGURATION
# =====================================================

NUM_NODES = 75
source = 0
destination = 55

G = nx.connected_watts_strogatz_graph(
    NUM_NODES, 4, 0.15, seed=42
)

for node in G.nodes():
    G.nodes[node]["status"] = "active"


# =====================================================
# 2. INITIALIZE COMMUNICATION LINKS
# =====================================================

link_rng = random.Random(100)

link_conditions = {
    "normal": 0,
    "degraded": 0,
    "poor": 0
}

for u, v in G.edges():

    condition = link_rng.choices(
        ["normal", "degraded", "poor"],
        weights=[70, 20, 10],
        k=1
    )[0]

    if condition == "normal":
        latency = link_rng.randint(5, 20)
        packet_loss = round(link_rng.uniform(0, 1), 2)
        bandwidth = link_rng.randint(70, 100)

    elif condition == "degraded":
        latency = link_rng.randint(30, 80)
        packet_loss = round(link_rng.uniform(2, 8), 2)
        bandwidth = link_rng.randint(20, 60)

    else:
        latency = link_rng.randint(80, 150)
        packet_loss = round(link_rng.uniform(8, 20), 2)
        bandwidth = link_rng.randint(5, 25)

    G.edges[u, v]["latency"] = latency
    G.edges[u, v]["packet_loss"] = packet_loss
    G.edges[u, v]["bandwidth"] = bandwidth
    G.edges[u, v]["status"] = "active"
    G.edges[u, v]["link_type"] = "original"

    link_conditions[condition] += 1


print("\nINITIAL NETWORK LINK CONDITIONS")
print("--------------------------------")
print("Normal links:", link_conditions["normal"])
print("Degraded links:", link_conditions["degraded"])
print("Poor links:", link_conditions["poor"])


# =====================================================
# 3. SAVE ORIGINAL NETWORK AND CONVENTIONAL ROUTE
# =====================================================

original_network = G.copy()

conventional_route = None
conventional_runtime = 0

start_time = time.perf_counter()

try:
    # Conventional routing selects a shortest-hop route
    conventional_route = nx.shortest_path(
        original_network,
        source=source,
        target=destination
    )

except nx.NetworkXNoPath:
    conventional_route = None

conventional_runtime = (
    time.perf_counter() - start_time
) * 1000


# =====================================================
# 4. COMBINED DISASTER SIMULATION
# =====================================================

random.seed(42)

disaster_results = simulate_combined_disaster(
    G,
    severity="medium"
)

congested_links = disaster_results["congested_links"]


# Save the network immediately after disaster effects.
# This graph does not contain the later emergency relay links.

disaster_network = G.copy()


# =====================================================
# 5. FINAL NETWORK STATUS AFTER DISASTER
# =====================================================

active_nodes = [
    n for n in G.nodes()
    if G.nodes[n]["status"] == "active"
]

failed_nodes = [
    n for n in G.nodes()
    if G.nodes[n]["status"] == "failed"
]

active_edges = [
    (u, v) for u, v in G.edges()
    if G.edges[u, v]["status"] == "active"
]

failed_edges = [
    (u, v) for u, v in G.edges()
    if G.edges[u, v]["status"] == "failed"
]

active_congested_edges = [
    (u, v) for u, v in congested_links
    if G.has_edge(u, v)
    and G.edges[u, v]["status"] == "active"
]


print("\nFINAL NETWORK STATUS AFTER COMBINED DISASTER")
print("--------------------------------------------")
print("Total Nodes:", G.number_of_nodes())
print("Active Nodes:", len(active_nodes))
print("Failed Nodes:", len(failed_nodes))
print("Total Links:", G.number_of_edges())
print("Active Links:", len(active_edges))
print("Failed Links:", len(failed_edges))
print("Congested Links:", len(active_congested_edges))


# =====================================================
# 6. COMMON LINK COST FUNCTION
# =====================================================

def calculate_link_cost(u, v, data):

    latency = data.get("latency", 10)
    packet_loss = data.get("packet_loss", 0)
    bandwidth = data.get("bandwidth", 100)

    return (
        latency / 50
        + packet_loss / 10
        + (100 - bandwidth) / 100
    )


# =====================================================
# 7. DYNAMIC DIJKSTRA ROUTING
# =====================================================

dynamic_network = nx.Graph()

for node in disaster_network.nodes():

    if disaster_network.nodes[node]["status"] == "active":
        dynamic_network.add_node(node)

for u, v, data in disaster_network.edges(data=True):

    if (
        data["status"] == "active"
        and disaster_network.nodes[u]["status"] == "active"
        and disaster_network.nodes[v]["status"] == "active"
    ):

        dynamic_network.add_edge(
            u,
            v,
            weight=calculate_link_cost(u, v, data)
        )


dynamic_route = None

start_time = time.perf_counter()

try:

    dynamic_route = nx.shortest_path(
        dynamic_network,
        source=source,
        target=destination,
        weight="weight"
    )

except (nx.NetworkXNoPath, nx.NodeNotFound):
    dynamic_route = None

dynamic_runtime = (
    time.perf_counter() - start_time
) * 1000


# =====================================================
# 8. HYBRID AI SELF-HEALING ROUTING
# =====================================================

print("\nSTARTING HYBRID AI SELF-HEALING")

start_time = time.perf_counter()

recovery_route = train_q_learning_route(
    G,
    source,
    destination,
    episodes=2000
)

hybrid_runtime = (
    time.perf_counter() - start_time
) * 1000

recovery_edges = []

if recovery_route:
    recovery_edges = list(
        zip(recovery_route, recovery_route[1:])
    )


# =====================================================
# 9. ROUTE PERFORMANCE CALCULATION
# =====================================================

def evaluate_route(graph, route):

    if not route:
        return None

    # Check that every node and link is operational
    for node in route:

        if node not in graph:
            return None

        if graph.nodes[node].get("status") != "active":
            return None

    for u, v in zip(route, route[1:]):

        if not graph.has_edge(u, v):
            return None

        if graph.edges[u, v].get("status") != "active":
            return None

    total_delay = 0
    total_cost = 0
    delivery_probability = 1.0

    for u, v in zip(route, route[1:]):

        data = graph.edges[u, v]

        latency = data.get("latency", 10)
        packet_loss = data.get("packet_loss", 0)

        total_delay += latency

        total_cost += calculate_link_cost(
            u, v, data
        )

        # Independent-link packet delivery estimate
        delivery_probability *= (
            1 - packet_loss / 100
        )

    return {
        "hops": len(route) - 1,
        "delay": total_delay,
        "cost": total_cost,
        "pdr": delivery_probability * 100
    }


# Evaluate all three routes against the final network.
# This checks the conventional and dynamic routes against
# the disaster, and the hybrid route against disaster + relays.

conventional_metrics = evaluate_route(
    G, conventional_route
)

dynamic_metrics = evaluate_route(
    G, dynamic_route
)

hybrid_metrics = evaluate_route(
    G, recovery_route
)


# =====================================================
# 10. PERFORMANCE COMPARISON
# =====================================================

print("\n")
print("=" * 65)
print("ROUTING PERFORMANCE COMPARISON")
print("=" * 65)

print("\nMETHOD 1: CONVENTIONAL ROUTING")
print("--------------------------------")

print("Original selected route:", conventional_route)

if conventional_metrics:

    print("Route status: AVAILABLE")
    print("Hops:", conventional_metrics["hops"])
    print("Estimated PDR:", round(conventional_metrics["pdr"], 2), "%")
    print("End-to-end link delay:", round(conventional_metrics["delay"], 2), "ms")
    print("Route cost:", round(conventional_metrics["cost"], 2))

else:

    print("Route status: FAILED AFTER DISASTER")
    print("Estimated PDR: 0.00 %")


print("\nMETHOD 2: DYNAMIC DIJKSTRA ROUTING")
print("-----------------------------------")

print("Selected route:", dynamic_route)

if dynamic_metrics:

    print("Route status: AVAILABLE")
    print("Hops:", dynamic_metrics["hops"])
    print("Estimated PDR:", round(dynamic_metrics["pdr"], 2), "%")
    print("End-to-end link delay:", round(dynamic_metrics["delay"], 2), "ms")
    print("Route cost:", round(dynamic_metrics["cost"], 2))

else:

    print("Route status: NO ROUTE AVAILABLE")
    print("Estimated PDR: 0.00 %")


print("\nMETHOD 3: HYBRID AI SELF-HEALING")
print("---------------------------------")

print("Selected route:", recovery_route)

if hybrid_metrics:

    print("Route status: AVAILABLE")
    print("Hops:", hybrid_metrics["hops"])
    print("Estimated PDR:", round(hybrid_metrics["pdr"], 2), "%")
    print("End-to-end link delay:", round(hybrid_metrics["delay"], 2), "ms")
    print("Route cost:", round(hybrid_metrics["cost"], 2))

else:

    print("Route status: NO RECOVERY ROUTE")
    print("Estimated PDR: 0.00 %")


# =====================================================
# 11. ALGORITHM EXECUTION TIME
# =====================================================

print("\nALGORITHM EXECUTION TIME")
print("------------------------")

print(
    "Conventional route calculation:",
    round(conventional_runtime, 4), "ms"
)

print(
    "Dynamic Dijkstra calculation:",
    round(dynamic_runtime, 4), "ms"
)

print(
    "Hybrid AI recovery and routing:",
    round(hybrid_runtime, 4), "ms"
)

print(
    "\nNote: These are measured Python execution times, "
    "not real-world network recovery times."
)


# =====================================================
# 12. RANDOM FOREST FAULT DETECTION
# =====================================================

model = train_fault_detector()

rng = np.random.default_rng(42)

ai_predictions = {}

for node in G.nodes():

    if G.nodes[node]["status"] == "failed":

        latency = rng.uniform(150, 500)
        packet_loss = rng.uniform(15, 60)
        bandwidth = rng.uniform(0, 25)
        missed_heartbeats = rng.integers(3, 9)

    else:

        latency = rng.uniform(5, 40)
        packet_loss = rng.uniform(0, 2)
        bandwidth = rng.uniform(60, 100)
        missed_heartbeats = rng.integers(0, 2)

    G.nodes[node]["latency"] = latency
    G.nodes[node]["packet_loss"] = packet_loss
    G.nodes[node]["bandwidth"] = bandwidth
    G.nodes[node]["missed_heartbeats"] = missed_heartbeats

    prediction = detect_node_status(
        model,
        latency,
        packet_loss,
        bandwidth,
        missed_heartbeats
    )

    ai_predictions[node] = prediction


# =====================================================
# 13. DISPLAY AI FAULT DETECTION RESULTS
# =====================================================

print("\nAI NODE FAULT DETECTION")
print("-----------------------")

for node, prediction in ai_predictions.items():
    print(f"Node {node}: {prediction}")


print("\nAI PREDICTION SUMMARY")

for status in ["Healthy", "Degraded", "Failed"]:

    count = sum(
        1 for prediction in ai_predictions.values()
        if prediction == status
    )

    print(f"{status}: {count}")


correct = sum(
    1 for node, prediction in ai_predictions.items()
    if prediction == (
        "Failed"
        if G.nodes[node]["status"] == "failed"
        else "Healthy"
    )
)

print(
    "Correct predictions:",
    correct,
    "/",
    G.number_of_nodes()
)


# =====================================================
# 14. PREPARE NETWORK VISUALIZATION
# =====================================================

pos = nx.spring_layout(G, seed=42)

normal_edges = [
    (u, v) for u, v in G.edges()
    if G.edges[u, v]["status"] == "active"
    and G.edges[u, v].get("link_type") != "emergency_relay"
    and (u, v) not in congested_links
    and (v, u) not in congested_links
]

congested_edges = [
    (u, v) for u, v in congested_links
    if G.has_edge(u, v)
    and G.edges[u, v]["status"] == "active"
]

relay_edges = [
    (u, v) for u, v, data in G.edges(data=True)
    if data.get("link_type") == "emergency_relay"
]

plt.figure(figsize=(15, 10))


# Normal links
nx.draw_networkx_edges(
    G, pos,
    edgelist=normal_edges,
    edge_color="gray",
    width=1.2,
    label="Normal Links"
)


# Congested links
nx.draw_networkx_edges(
    G, pos,
    edgelist=congested_edges,
    edge_color="orange",
    style="dashed",
    width=2,
    label="Congested Links"
)


# Failed links
nx.draw_networkx_edges(
    G, pos,
    edgelist=failed_edges,
    edge_color="red",
    style="dashed",
    width=1.5,
    label="Failed Links"
)


# Emergency relay links
if relay_edges:

    nx.draw_networkx_edges(
        G, pos,
        edgelist=relay_edges,
        edge_color="purple",
        style="dashed",
        width=3,
        label="Emergency Relay Links"
    )


# Q-Learning recovery route
if recovery_edges:

    nx.draw_networkx_edges(
        G, pos,
        edgelist=recovery_edges,
        edge_color="blue",
        width=3.5,
        label="AI Recovery Route"
    )


# =====================================================
# 15. DRAW NODES USING AI PREDICTIONS
# =====================================================

healthy_nodes = [
    n for n, p in ai_predictions.items()
    if p == "Healthy"
]

degraded_nodes = [
    n for n, p in ai_predictions.items()
    if p == "Degraded"
]

predicted_failed_nodes = [
    n for n, p in ai_predictions.items()
    if p == "Failed"
]


nx.draw_networkx_nodes(
    G, pos,
    nodelist=healthy_nodes,
    node_color="green",
    node_size=300,
    label="AI Healthy"
)

nx.draw_networkx_nodes(
    G, pos,
    nodelist=degraded_nodes,
    node_color="orange",
    node_size=350,
    label="AI Degraded"
)

nx.draw_networkx_nodes(
    G, pos,
    nodelist=predicted_failed_nodes,
    node_color="red",
    node_size=350,
    label="AI Failed"
)

nx.draw_networkx_labels(
    G, pos,
    font_size=7
)


# =====================================================
# 16. FINAL VISUALIZATION
# =====================================================

plt.title(
    "AI Disaster Mesh Network - "
    "Combined Disaster and Self-Healing Recovery"
)

plt.legend()
plt.axis("off")
plt.tight_layout()
plt.show()