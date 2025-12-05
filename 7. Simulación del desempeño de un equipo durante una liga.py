import simpy
import random

# --- CONFIGURACIÓN DE LA SIMULACIÓN ---
# SEMILLA = 42  # Sale los mismos resultados si se descomenta la seed
NUM_SIMULACIONES = 100
NUM_EQUIPOS = 10
TIEMPO_PARTIDO = 2
ESTADIOS_DISPONIBLES = 3

class Equipo:
    def __init__(self, id, nombre, fuerza):
        self.id = id
        self.nombre = nombre
        self.fuerza = fuerza
        # Estadísticas Completas
        self.puntos = 0
        self.goles_favor = 0
        self.goles_contra = 0
        self.partidos_jugados = 0
        self.ganados = 0
        self.empatados = 0
        self.perdidos = 0

    def reset(self):
        """Reinicia todas las estadísticas a cero."""
        self.puntos = 0
        self.goles_favor = 0
        self.goles_contra = 0
        self.partidos_jugados = 0
        self.ganados = 0
        self.empatados = 0
        self.perdidos = 0

    @property
    def diferencia_goles(self):
        return self.goles_favor - self.goles_contra

class LigaSimulation:
    def __init__(self, env, equipos):
        self.env = env
        self.equipos = equipos
        # Recurso limitado (SimPy): Estadios
        self.estadios = simpy.Resource(env, capacity=ESTADIOS_DISPONIBLES)

    def calcular_probabilidades(self, local, visita):
        # Variable Aleatoria Continua (random.uniform)
        factor_suerte_local = random.uniform(0.9, 1.15)
        factor_suerte_visita = random.uniform(0.9, 1.15)

        fuerza_real_local = local.fuerza * factor_suerte_local + 5
        fuerza_real_visita = visita.fuerza * factor_suerte_visita
        diferencia = fuerza_real_local - fuerza_real_visita

        p_local = 0.45 + (diferencia / 200)
        p_visita = 0.25 - (diferencia / 200)
        
        p_local = max(0.05, p_local)
        p_visita = max(0.05, p_visita) 
        p_empate = max(0.05, 1 - (p_local + p_visita))

        return [p_local, p_empate, p_visita]

    def proceso_partido(self, local, visita, jornada):
        # Evento Discreto: Solicitar estadio y esperar tiempo
        with self.estadios.request() as peticion:
            yield peticion 
            yield self.env.timeout(TIEMPO_PARTIDO)

            # Variable Aleatoria Discreta (random.choices)
            probs = self.calcular_probabilidades(local, visita)
            resultados_posibles = ["L", "E", "V"]
            resultado = random.choices(resultados_posibles, weights=probs, k=1)[0]

            # Definir goles (random.randint) y actualizar Ganados/Empatados/Perdidos
            if resultado == "L":
                goles_local = random.randint(1, 4)
                goles_visita = random.randint(0, goles_local - 1)
                
                local.puntos += 3
                local.ganados += 1
                visita.perdidos += 1
                
            elif resultado == "V":
                goles_visita = random.randint(1, 4)
                goles_local = random.randint(0, goles_visita - 1)
                
                visita.puntos += 3
                visita.ganados += 1
                local.perdidos += 1
                
            else:
                goles_local = random.randint(0, 3)
                goles_visita = goles_local
                
                local.puntos += 1
                visita.puntos += 1
                local.empatados += 1
                visita.empatados += 1

            # Actualiza todos los Goles
            local.goles_favor += goles_local
            local.goles_contra += goles_visita
            visita.goles_favor += goles_visita
            visita.goles_contra += goles_local
            
            local.partidos_jugados += 1
            visita.partidos_jugados += 1

    def ejecutar_temporada(self):
        matchups = []
        for i in range(len(self.equipos)):
            for j in range(i + 1, len(self.equipos)):
                matchups.append((self.equipos[i], self.equipos[j]))
                matchups.append((self.equipos[j], self.equipos[i]))
        
        # Aleatoriedad en calendario (random.sample)
        calendario_mezclado = random.sample(matchups, k=len(matchups))
        matches_per_week = len(self.equipos) // 2
        
        jornada_actual = 1
        for i in range(0, len(calendario_mezclado), matches_per_week):
            bloque_partidos = calendario_mezclado[i : i + matches_per_week]
            for local, visita in bloque_partidos:
                self.env.process(self.proceso_partido(local, visita, jornada_actual))
            
            yield self.env.timeout(24)
            jornada_actual += 1

def main():
    # random.seed(SEMILLA) #Descomentar para repetir resultados
    
    nombres = [
        "Tigres", "America", "Rayados", "Chivas", "Toluca", 
        "Pachuca", "Cruz Azul", "Pumas", "Leon", "Atlas"
    ]
    fuerzas_posibles = range(60, 95)
    
    equipos = []
    print("--- GENERANDO EQUIPOS (Fuerza Aleatoria) ---")
    for i, nom in enumerate(nombres):
        fuerza = random.choice(fuerzas_posibles)
        equipos.append(Equipo(i, nom, fuerza))
        print(f"- {nom} (Fuerza: {fuerza})")

    print(f"\n--- INICIANDO MONTE CARLO ({NUM_SIMULACIONES} Partidos) ---")
    
    historial_posiciones = {}
    for eq in equipos:
        historial_posiciones[eq.nombre] = []

    # Metodo de Monte Carlo aplicado
    for n in range(NUM_SIMULACIONES):
        for eq in equipos:
            eq.reset()

        env = simpy.Environment()
        liga = LigaSimulation(env, equipos)
        env.process(liga.ejecutar_temporada())
        env.run() 

        # Ordena la tabla (Puntos > Diferencia de Goles)
        tabla_temporada = sorted(equipos, key=lambda x: (x.puntos, x.diferencia_goles), reverse=True)
        
        for rank, equipo in enumerate(tabla_temporada):
            historial_posiciones[equipo.nombre].append(rank + 1)
        

        if n == NUM_SIMULACIONES - 1:
            print(f"\n=== TABLA FINAL SIMULADA COMPLETA (Partidos #{n+1}) ===")
            
            # Encabezados Completos
            header = (f"{'Pos':<3} | {'Equipo':<12} | {'Jugados':<7} | {'Ganados':<7} | "
                      f"{'Empates':<7} | {'Perdidos':<8} | {'G.Favor':<7} | {'G.Contra':<8} | "
                      f"{'Dif. Goles':<10} | {'Puntos':<6}")
            
            print("-" * len(header))
            print(header)
            print("-" * len(header))
            
            for rank, eq in enumerate(tabla_temporada):
                linea = (f"{rank+1:<3} | {eq.nombre:<12} | {eq.partidos_jugados:<7} | {eq.ganados:<7} | "
                         f"{eq.empatados:<7} | {eq.perdidos:<8} | {eq.goles_favor:<7} | {eq.goles_contra:<8} | "
                         f"{eq.diferencia_goles:<10} | {eq.puntos:<6}")
                print(linea)
            print("-" * len(header))

    # --- ESTADÍSTICAS FINALES ---
    print("\n\n=== RESULTADOS AGREGADOS (DISTRIBUCIÓN Y CLASIFICACIÓN) ===")
    print(f"{'Equipo':<12} | {'Fuerza':<6} | {'Pos. Promedio':<15} | {'% Campeón':<12} | {'% Liguilla (Top4)':<15}")
    print("-" * 75)
    
    stats_finales = []
    for eq in equipos:
        posiciones = historial_posiciones[eq.nombre]
        promedio = sum(posiciones) / len(posiciones)
        veces_campeon = posiciones.count(1)
        prob_campeon = (veces_campeon / NUM_SIMULACIONES) * 100
        veces_liguilla = sum(1 for p in posiciones if p <= 4)
        prob_liguilla = (veces_liguilla / NUM_SIMULACIONES) * 100
        
        stats_finales.append((eq, promedio, prob_campeon, prob_liguilla))
    
    stats_finales.sort(key=lambda x: x[2], reverse=True)
    
    for eq, prom, p_camp, p_lig in stats_finales:
        print(f"{eq.nombre:<12} | {eq.fuerza:<6} | {prom:.2f}            | {p_camp:5.1f}%       | {p_lig:5.1f}%")

if __name__ == "__main__":
    main()