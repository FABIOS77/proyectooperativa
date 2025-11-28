import pulp
import pandas as pd

class SupplyChainOptimizer:
    
    @staticmethod
    def solve_transportation(origins, destinations, costs_matrix):
        """
        Resuelve el problema de transporte minimizando costos.
        
        :param origins: Lista de dicts [{'id': 'F1', 'supply': 500}, ...]
        :param destinations: Lista de dicts [{'id': 'C1', 'demand': 300}, ...]
        :param costs_matrix: Lista de listas donde costs[i][j] es el costo de origen i a destino j
        """
        
        # 1. Validación básica de datos
        total_supply = sum(o['supply'] for o in origins)
        total_demand = sum(d['demand'] for d in destinations)
        
        # Nota: En la vida real, si Supply < Demand, el problema es infactible.
        # Aquí permitiremos que resuelva lo que pueda o agregaremos lógica de penalización.
        # Por ahora asumimos que el usuario ingresa datos balanceados o Supply >= Demand.

        # 2. Definir el Problema (Minimización)
        prob = pulp.LpProblem("Transport_Optimization", pulp.LpMinimize)

        # 3. Crear Variables de Decisión
        # x[i][j] = cantidad enviada desde origen i a destino j
        rows = range(len(origins))
        cols = range(len(destinations))
        
        routes = [(i, j) for i in rows for j in cols]
        
        # Variables continuas (o Integer si se requieren cajas enteras, usaremos Continuous para velocidad)
        vars_dict = pulp.LpVariable.dicts("Route", (rows, cols), lowBound=0, cat='Continuous')

        # 4. Función Objetivo: Minimizar Costo Total
        # Suma de (Costo Unitario * Cantidad Enviada)
        prob += pulp.lpSum([vars_dict[i][j] * costs_matrix[i][j] for (i, j) in routes])

        # 5. Restricciones
        
        # A) Restricción de Oferta: Lo que sale de cada origen no puede superar su capacidad
        for i in rows:
            prob += pulp.lpSum([vars_dict[i][j] for j in cols]) <= origins[i]['supply'], f"Supply_Constraint_{i}"

        # B) Restricción de Demanda: Cada destino debe recibir exactamente lo que pide
        # (Si Supply >= Demand. Si no, debería ser <= para evitar infactibilidad)
        for j in cols:
            prob += pulp.lpSum([vars_dict[i][j] for i in rows]) == destinations[j]['demand'], f"Demand_Constraint_{j}"

        # 6. Resolver
        prob.solve(pulp.PULP_CBC_CMD(msg=False)) # msg=False oculta logs técnicos en consola

        # 7. Formatear Resultados
        status = pulp.LpStatus[prob.status]
        
        if status != 'Optimal':
            return {"status": status, "error": "No se encontró solución óptima (verificar oferta vs demanda)."}

        results = []
        for i in rows:
            for j in cols:
                amount = vars_dict[i][j].varValue
                if amount and amount > 0: # Solo guardamos rutas con envío > 0
                    results.append({
                        "source_id": origins[i]['id'],
                        "source_name": origins[i].get('name', origins[i]['id']),
                        "dest_id": destinations[j]['id'],
                        "dest_name": destinations[j].get('name', destinations[j]['id']),
                        "amount": amount,
                        "unit_cost": costs_matrix[i][j],
                        "total_cost": amount * costs_matrix[i][j]
                    })

        return {
            "status": "Optimal",
            "total_cost": pulp.value(prob.objective),
            "allocations": results
        }

    @staticmethod
    def solve_assignment(workers, tasks, costs_matrix, maximize=False):
        """
        Resuelve el problema de asignación (Assignment Problem).
        Puede ser Minimizar Costos o Maximizar Beneficios/Eficiencia.
        """
        
        prob_type = pulp.LpMaximize if maximize else pulp.LpMinimize
        prob = pulp.LpProblem("Assignment_Optimization", prob_type)
        
        rows = range(len(workers))
        cols = range(len(tasks))
        
        # Variables Binarias (0 o 1): ¿Se asigna el trabajador i a la tarea j?
        x = pulp.LpVariable.dicts("Assign", (rows, cols), cat='Binary')

        # Función Objetivo
        prob += pulp.lpSum([x[i][j] * costs_matrix[i][j] for i in rows for j in cols])

        # Restricciones
        
        # A) Cada trabajador se asigna a MÁXIMO 1 tarea
        for i in rows:
            prob += pulp.lpSum([x[i][j] for j in cols]) <= 1, f"Worker_Constraint_{i}"
            
        # B) Cada tarea debe ser realizada por EXACTAMENTE 1 trabajador
        # (Asumiendo #Trabajadores >= #Tareas. Si no, ajustar restricción)
        for j in cols:
            prob += pulp.lpSum([x[i][j] for i in rows]) == 1, f"Task_Constraint_{j}"

        prob.solve(pulp.PULP_CBC_CMD(msg=False))
        
        status = pulp.LpStatus[prob.status]
        if status != 'Optimal':
            return {"status": status, "error": "No se pudo asignar. Verifique número de recursos."}

        assignments = []
        for i in rows:
            for j in cols:
                if x[i][j].varValue == 1:
                    assignments.append({
                        "worker_id": workers[i]['id'],
                        "worker_name": workers[i].get('name', workers[i]['id']),
                        "task_id": tasks[j]['id'],
                        "task_name": tasks[j].get('name', tasks[j]['id']),
                        "cost_value": costs_matrix[i][j]
                    })

        return {
            "status": "Optimal",
            "total_value": pulp.value(prob.objective),
            "assignments": assignments
        }