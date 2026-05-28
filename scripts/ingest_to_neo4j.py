import csv
import os
import time
from neo4j import GraphDatabase

# Configuration
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "password"

PRODUCT_FILE = "product_crawled.csv"
BEHAVIOR_FILE = "data_user500.csv"

class Neo4jIngestor:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def clear_database(self):
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("Database cleared.")

    def create_constraints(self):
        with self.driver.session() as session:
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (p:Product) REQUIRE p.id IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (b:Brand) REQUIRE b.name IS UNIQUE")
            print("Constraints created.")

    def ingest_products(self, file_path):
        if not os.path.exists(file_path):
            project_root_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "product_crawled.csv")
            if os.path.exists(project_root_file):
                file_path = project_root_file
            else:
                print(f"Product file {file_path} not found.")
                return

        with self.driver.session() as session:
            with open(file_path, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    session.run("""
                        MERGE (p:Product {id: $id})
                        SET p.name = $name, p.price = toFloat($price), p.image_url = $image_url, p.product_id = $id
                        MERGE (c:Category {name: $category})
                        MERGE (b:Brand {name: $brand})
                        MERGE (p)-[:BELONGS_TO]->(c)
                        MERGE (p)-[:MADE_BY]->(b)
                    """, {
                        "id": row["id"],
                        "name": row["name"],
                        "price": row["price"],
                        "image_url": row.get("image_url", ""),
                        "category": row["category"] or "Uncategorized",
                        "brand": row["brand"] or "Unknown"
                    })
        print("Products ingested.")

    def ingest_behavior(self, file_path):
        if not os.path.exists(file_path):
            if os.path.exists("./data_user500.csv"):
                file_path = "./data_user500.csv"
            else:
                print(f"Behavior file {file_path} not found.")
                return

        # Load all behavior data
        rows = []
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append({
                    "user_id": str(row["user_id"]),
                    "product_id": str(row["product_id"]),
                    "action": row["action"].upper().replace(" ", "_"),
                    "timestamp": row["timestamp"]
                })

        # Group by action to avoid dynamic relationship types in Cypher
        unique_actions = set(r["action"] for r in rows)
        
        with self.driver.session() as session:
            for action in unique_actions:
                batch = [r for r in rows if r["action"] == action]
                print(f"Ingesting batch for action: {action} ({len(batch)} rows)...")
                session.run(f"""
                    UNWIND $batch AS item
                    MERGE (u:User {{id: item.user_id}})
                    WITH u, item
                    MATCH (p:Product {{id: item.product_id}})
                    MERGE (u)-[r:{action}]->(p)
                    SET r.timestamp = item.timestamp
                """, {"batch": batch})
        print("Behavioral data ingested.")

def main():
    print("Connecting to Neo4j...")
    max_retries = 10
    ingestor = None
    for i in range(max_retries):
        try:
            ingestor = Neo4jIngestor(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
            with ingestor.driver.session() as session:
                session.run("RETURN 1")
            break
        except Exception as e:
            print(f"Attempt {i+1} failed: {e}")
            time.sleep(5)
    
    if not ingestor:
        print("Could not connect to Neo4j.")
        return

    try:
        ingestor.clear_database()
        ingestor.create_constraints()
        ingestor.ingest_products(PRODUCT_FILE)
        ingestor.ingest_behavior(BEHAVIOR_FILE)
    finally:
        ingestor.close()
        print("Done.")

if __name__ == "__main__":
    main()
