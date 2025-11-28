from flask import Flask, jsonify, request
from flask_cors import CORS
from services.optimizer import SupplyChainOptimizer

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}}) # Permitir todas las conexiones en desarrollo

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "online",
        "backend": "Python Flask + PuLP",
        "version": "1.0.0"
    })

# --- ENDPOINT 1: OPTIMIZACIÓN DE TRANSPORTE ---
@app.route('/api/optimize/transport', methods=['POST'])
def optimize_transport():
    try:
        data = request.json
        
        # Extraer datos del JSON enviado por Angular
        origins = data.get('origins', [])
        destinations = data.get('destinations', [])
        costs_matrix = data.get('costs', [])

        # Validaciones básicas
        if not origins or not destinations or not costs_matrix:
            return jsonify({"error": "Faltan datos (origenes, destinos o matriz)"}), 400

        # Llamar al cerebro matemático
        result = SupplyChainOptimizer.solve_transportation(origins, destinations, costs_matrix)
        
        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- ENDPOINT 2: OPTIMIZACIÓN DE ASIGNACIÓN ---
@app.route('/api/optimize/assignment', methods=['POST'])
def optimize_assignment():
    try:
        data = request.json
        
        workers = data.get('row_items', []) # Ej: Conductores
        tasks = data.get('col_items', [])   # Ej: Rutas
        matrix = data.get('costs', [])      # Matriz de costos/beneficios
        maximize = data.get('maximize', False) # Boolean

        if not workers or not tasks or not matrix:
            return jsonify({"error": "Datos incompletos para asignación"}), 400

        result = SupplyChainOptimizer.solve_assignment(workers, tasks, matrix, maximize)
        
        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)