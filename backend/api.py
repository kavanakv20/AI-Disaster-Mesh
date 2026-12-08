
import random
import time
from typing import Literal

import networkx as nx
import numpy as np

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ai.fault_detector import train_fault_detector, detect_node_status
from ai.q_learning import train_q_learning_route

from disaster.disaster_simulation import (
    simulate_earthquake,
    simulate_flood,
    simulate_congestion,
    simulate_combined_disaster,
)


# =========================================================
# 1. FASTAPI CONFIGURATION
# =========================================================

app = FastAPI(
    title="AI Disaster Mesh Network API",
    description="API for disaster simulation and AI self-healing mesh networks",
    version="1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SimulationRequest(BaseModel):
    scenario: Literal[
        "earthquake",
        "flood",
        "congestion",
        "combined"
    ] = "combined"

    severity: Literal["low", "medium", "high"] = "medium"


# =========================================================
# 2. CREATE THE VIRTUAL NETWORK
# =========================================================

def create_network():

    random.seed(42)

    rng = random.Random(100)

    G = nx.connected_watts_strogatz_graph(
        75, 4, 0.15, seed=42
    )

    coordinate_rng = random.Random(42)

    for node in G.nodes():

        G.nodes[node]["status"] = "active"

        # Virtual geographic coordinates for flood
        # simulation and emergency relay selection.
        G.nodes[node]["x"] = coordinate_rng.random()
        G.nodes[node]["y"] = coordinate_rng.random()

    link_conditions = {
        "normal": 0,
        "degraded": 0,
        "poor": 0
    }

    for u, v in G.edges():

        condition = rng.choices(
            ["normal", "degraded", "poor"],
            weights=[70, 20, 10],
            k=1
        )[0]

        if condition == "normal":
            latency = rng.randint(5, 20)
            packet_loss = round(rng.uniform(0, 1), 2)
            bandwidth = rng.randint(70, 100)

        elif condition == "degraded":
            latency = rng.randint(30, 80)
            packet_loss = round(rng.uniform(2, 8), 2)
            bandwidth = rng.randint(20, 60)

        else:
            latency = rng.randint(80, 150)
            packet_loss = round(rng.uniform(8, 20), 2)
            bandwidth = rng.randint(5, 25)

        G.edges[u, v].update({
            "latency": latency,
            "packet_loss": packet_loss,
            "bandwidth": bandwidth,
            "status": "active",
            "link_type": "original",
            "condition": condition
        })

        link_conditions[condition] += 1

    return G, link_conditions


# =========================================================
# 3. LINK COST
# =========================================================

def calculate_link_cost(u, v, data):

    latency = data.get("latency", 10)
    packet_loss = data.get("packet_loss", 0)
    bandwidth = data.get("bandwidth", 100)

    return (
        latency / 50
        + packet_loss / 10
        + (100 - bandwidth) / 100
    )


# =========================================================
# 4. ROUTE EVALUATION
# =========================================================

def evaluate_route(graph, route):

    if not route:
        return None

    for node in route:

        if node not in graph:
            return None

        if graph.nodes[node].get("status") != "active":
            return None

    total_delay = 0
    total_cost = 0
    delivery_probability = 1.0

    for u, v in zip(route, route[1:]):

        if not graph.has_edge(u, v):
            return None

        data = graph.edges[u, v]

        if data.get("status") != "active":
            return None

        total_delay += data.get("latency", 10)

        total_cost += calculate_link_cost(u, v, data)

        delivery_probability *= (
            1 - data.get("packet_loss", 0) / 100
        )

    return {
        "hops": len(route) - 1,
        "delay_ms": round(total_delay, 2),
        "cost": round(total_cost, 2),
        "pdr": round(delivery_probability * 100, 2)
    }


# =========================================================
# 5. RUN DISASTER SIMULATION
# =========================================================

def apply_disaster(G, scenario, severity):

    if scenario == "earthquake":

        simulate_earthquake(G, severity)

    elif scenario == "flood":

        simulate_flood(G, severity)

    elif scenario == "congestion":

        simulate_congestion(G, severity)

    elif scenario == "combined":

        simulate_combined_disaster(G, severity)

    else:

        raise ValueError("Unsupported disaster scenario")


# =========================================================
# 6. MAIN SIMULATION ENGINE
# =========================================================

def run_simulation(scenario, severity):

    try:

        G, initial_conditions = create_network()

        source = 0
        destination = 55

        # ---------------------------------------------
        # Original conventional route
        # ---------------------------------------------

        try:

            conventional_route = nx.shortest_path(
                G,
                source=source,
                target=destination
            )

        except nx.NetworkXNoPath:

            conventional_route = None

        # Save initial link properties to identify
        # links affected by congestion.

        original_link_metrics = {
            (u, v): {
                "latency": data["latency"],
                "packet_loss": data["packet_loss"],
                "bandwidth": data["bandwidth"]
            }
            for u, v, data in G.edges(data=True)
        }

        # ---------------------------------------------
        # Apply selected disaster
        # ---------------------------------------------

        random.seed(42)

        disaster_start = time.perf_counter()

        apply_disaster(G, scenario, severity)

        disaster_runtime = (
            time.perf_counter() - disaster_start
        ) * 1000

        # Save graph after disaster but before recovery.

        disaster_network = G.copy()

        # ---------------------------------------------
        # Network status
        # ---------------------------------------------

        active_nodes = [
            n for n in G.nodes()
            if G.nodes[n]["status"] == "active"
        ]

        failed_nodes = [
            n for n in G.nodes()
            if G.nodes[n]["status"] == "failed"
        ]

        active_edges = [
            (u, v)
            for u, v, data in G.edges(data=True)
            if data["status"] == "active"
        ]

        failed_edges = [
            (u, v)
            for u, v, data in G.edges(data=True)
            if data["status"] == "failed"
        ]

        # Identify congested links by comparing
        # their values before and after the disaster.

        congested_edges = []

        for u, v, data in G.edges(data=True):

            original = original_link_metrics.get((u, v))

            if original is None:
                continue

            changed = (
                data["latency"] > original["latency"]
                or data["packet_loss"] > original["packet_loss"]
                or data["bandwidth"] < original["bandwidth"]
            )

            if changed and data["status"] == "active":
                congested_edges.append((u, v))

        # ---------------------------------------------
        # Dynamic Dijkstra
        # ---------------------------------------------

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

        dynamic_start = time.perf_counter()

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
            time.perf_counter() - dynamic_start
        ) * 1000

        # ---------------------------------------------
        # Hybrid AI self-healing routing
        # ---------------------------------------------

        hybrid_start = time.perf_counter()

        recovery_route = train_q_learning_route(
            G,
            source,
            destination,
            episodes=2000
        )

        hybrid_runtime = (
            time.perf_counter() - hybrid_start
        ) * 1000

        # ---------------------------------------------
        # Performance evaluation
        # ---------------------------------------------

        conventional_metrics = evaluate_route(
            G, conventional_route
        )

        dynamic_metrics = evaluate_route(
            G, dynamic_route
        )

        hybrid_metrics = evaluate_route(
            G, recovery_route
        )

        # ---------------------------------------------
        # Random Forest fault detection
        # ---------------------------------------------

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

            prediction = detect_node_status(
                model,
                latency,
                packet_loss,
                bandwidth,
                missed_heartbeats
            )

            ai_predictions[node] = prediction

            G.nodes[node]["ai_prediction"] = prediction
            G.nodes[node]["latency"] = float(latency)
            G.nodes[node]["packet_loss"] = float(packet_loss)
            G.nodes[node]["bandwidth"] = float(bandwidth)

        prediction_summary = {
            status: sum(
                1 for prediction in ai_predictions.values()
                if prediction == status
            )
            for status in ["Healthy", "Degraded", "Failed"]
        }

        # ---------------------------------------------
        # Network visualization coordinates
        # ---------------------------------------------

        positions = nx.spring_layout(G, seed=42)

        nodes_data = []

        for node in G.nodes():

            x, y = positions[node]

            nodes_data.append({
                "id": int(node),
                "x": round(float(x), 5),
                "y": round(float(y), 5),
                "status": G.nodes[node]["status"],
                "prediction": ai_predictions[node]
            })

        links_data = []

        for u, v, data in G.edges(data=True):

            links_data.append({
                "source": int(u),
                "target": int(v),
                "status": data["status"],
                "latency": float(data.get("latency", 0)),
                "packet_loss": float(data.get("packet_loss", 0)),
                "bandwidth": float(data.get("bandwidth", 0)),
                "type": data.get("link_type", "original"),
                "congested": (u, v) in congested_edges
                    or (v, u) in congested_edges
            })

        # ---------------------------------------------
        # Relay and route details
        # ---------------------------------------------

        relay_links = [
            [int(u), int(v)]
            for u, v, data in G.edges(data=True)
            if data.get("link_type") == "emergency_relay"
        ]

        recovery_edges = []

        if recovery_route:

            recovery_edges = [
                [int(u), int(v)]
                for u, v in zip(
                    recovery_route,
                    recovery_route[1:]
                )
            ]

        # ---------------------------------------------
        # Performance comparison
        # ---------------------------------------------

        def route_result(route, metrics):

            return {
                "available": metrics is not None,
                "route": route,
                "metrics": metrics
            }

        comparison = {
            "conventional": route_result(
                conventional_route,
                conventional_metrics
            ),
            "dynamic_dijkstra": route_result(
                dynamic_route,
                dynamic_metrics
            ),
            "hybrid_ai": route_result(
                recovery_route,
                hybrid_metrics
            )
        }

        # ---------------------------------------------
        # Final response
        # ---------------------------------------------

        return {
            "success": True,

            "scenario": scenario,
            "severity": severity,

            "network": {
                "total_nodes": G.number_of_nodes(),
                "active_nodes": len(active_nodes),
                "failed_nodes": len(failed_nodes),
                "total_links": G.number_of_edges(),
                "active_links": sum(
                    1 for _, _, d in G.edges(data=True)
                    if d["status"] == "active"
                ),
                "failed_links": sum(
                    1 for _, _, d in G.edges(data=True)
                    if d["status"] == "failed"
                ),
                "congested_links": len(congested_edges),
                "initial_link_conditions": initial_conditions
            },

            "ai": {
                "predictions": prediction_summary,
                "node_predictions": {
                    str(k): v
                    for k, v in ai_predictions.items()
                }
            },

            "recovery": {
                "route": recovery_route,
                "route_edges": recovery_edges,
                "emergency_relays": relay_links,
                "relay_count": len(relay_links)
            },

            "comparison": comparison,

            "execution_time_ms": {
                "disaster_simulation": round(disaster_runtime, 4),
                "dynamic_dijkstra": round(dynamic_runtime, 4),
                "hybrid_ai": round(hybrid_runtime, 4)
            },

            "nodes": nodes_data,
            "links": links_data
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Simulation failed: {str(error)}"
        )


# =========================================================
# 7. API ENDPOINTS
# =========================================================

@app.get("/")
def home():

    return {
        "message": "AI Disaster Mesh Network API is running",
        "status": "online"
    }


@app.get("/api/health")
def health():

    return {
        "status": "healthy",
        "service": "AI Disaster Mesh Network"
    }


@app.post("/api/simulate")
def simulate(request: SimulationRequest):

    return run_simulation(
        request.scenario,
        request.severity
    )
