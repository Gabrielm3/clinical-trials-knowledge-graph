from flask import Flask, jsonify, request
from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
from neo4j import GraphDatabase

app = Flask(__name__)
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

@app.route('/trials', methods=['GET'])
def get_trials():
    with driver.session() as session:
        result = session.run("MATCH (t:Trial) RETURN t")
        trials = [dict(record["t"].items()) for record in result]
    return jsonify(trials)

@app.route('/trials/<nct>', methods=['GET'])
def get_trial(nct):
    with driver.session() as session:
        result = session.run("MATCH (t:Trial {nct_number: $nct}) RETURN t", nct=nct)
        record = result.single()
        if record:
            return jsonify(dict(record["t"].items()))
        else:
            return jsonify({"error": "Trial not found"}), 404

@app.route('/search', methods=['POST'])
def search():
    data = request.json
    query = data.get('query', '')
    if not query:
        return jsonify({"error": "Query parameter is required"}), 400
    
    with driver.session() as session:
        # Busca case-insensitive no título
        result = session.run(
            "MATCH (t:Trial) WHERE toLower(t.title) CONTAINS toLower($query) RETURN t LIMIT 20",
            query=query
        )
        trials = [dict(record["t"].items()) for record in result]
    return jsonify(trials)

@app.route('/stats', methods=['GET'])
def get_stats():
    """Endpoint para estatísticas gerais"""
    with driver.session() as session:
        # Total de trials
        result = session.run("MATCH (t:Trial) RETURN count(t) as total")
        total_trials = result.single()["total"]
        
        # Top condições
        result = session.run("""
            MATCH (c:Condition)<-[:HAS_CONDITION]-(t:Trial) 
            RETURN c.name as condition, count(t) as count 
            ORDER BY count DESC LIMIT 5
        """)
        top_conditions = result.data()
        
        # Top sponsors
        result = session.run("""
            MATCH (s:Sponsor)<-[:SPONSORED_BY]-(t:Trial) 
            RETURN s.name as sponsor, count(t) as count 
            ORDER BY count DESC LIMIT 5
        """)
        top_sponsors = result.data()
        
    return jsonify({
        "total_trials": total_trials,
        "top_conditions": top_conditions,
        "top_sponsors": top_sponsors
    })

if __name__ == '__main__':
    app.run(debug=True)
