"""Real place names used to rename settlements by location.

Order = priority: a new settlement takes the highest-priority unused name
within reach, so big cities get claimed first. Population order is
approximate (IBGE 2022 census, rounded); every other municipality of the
loaded states follows as a fallback, so the list never runs out.
"""

# Paraná, roughly by population
PR_PRIORITY = [
    "Curitiba", "Londrina", "Maringá", "Ponta Grossa", "Cascavel", "São José dos Pinhais",
    "Foz do Iguaçu", "Colombo", "Guarapuava", "Araucária", "Toledo", "Fazenda Rio Grande",
    "Paranaguá", "Campo Largo", "Apucarana", "Pinhais", "Arapongas", "Almirante Tamandaré",
    "Piraquara", "Umuarama", "Cambé", "Campo Mourão", "Francisco Beltrão", "Sarandi",
    "Paranavaí", "Pato Branco", "Cianorte", "Telêmaco Borba", "Castro", "Rolândia",
    "Irati", "União da Vitória", "Marechal Cândido Rondon", "Ibiporã", "Prudentópolis",
    "Palmas", "Cornélio Procópio", "Medianeira", "Lapa", "São Mateus do Sul",
    "Santo Antônio da Platina", "Dois Vizinhos", "Jacarezinho", "Matinhos", "Guaratuba",
    "Jaguariaíva", "Quedas do Iguaçu", "Mandaguari", "Assis Chateaubriand", "Palmeira",
    "Ivaiporã", "Laranjeiras do Sul", "Imbituva", "Guaíra", "Pitanga", "Rio Negro",
    "Bandeirantes", "Pontal do Paraná", "Ibaiti", "Goioerê", "Arapoti", "Nova Esperança",
    "Reserva", "Santa Helena", "Loanda", "Coronel Vivida", "Jandaia do Sul", "Siqueira Campos",
    "Wenceslau Braz", "Tibagi", "Antonina", "Capanema", "Realeza", "Terra Rica",
    "Sertanópolis", "Morretes", "General Carneiro", "Mallet", "Rebouças", "Porecatu",
    "Paranacity", "Guaraqueçaba",
]

NEIGHBOR_PRIORITY = {
    "35": ["Presidente Prudente", "Ourinhos", "Assis", "Itapeva", "Avaré", "Botucatu", "Registro",
           "Itararé", "Capão Bonito", "Iguape", "Cananéia", "Presidente Epitácio", "Santa Cruz do Rio Pardo",
           "Piraju", "Teodoro Sampaio", "Apiaí", "Eldorado"],
    "42": ["Joinville", "Blumenau", "Chapecó", "Itajaí", "Jaraguá do Sul", "Brusque", "São Bento do Sul",
           "Caçador", "Concórdia", "Canoinhas", "Mafra", "Xanxerê", "Porto União", "São Miguel do Oeste",
           "Joaçaba", "São Francisco do Sul", "Rio Negrinho", "Itapoá", "Dionísio Cerqueira"],
    "50": ["Dourados", "Naviraí", "Nova Andradina", "Ivinhema", "Mundo Novo", "Eldorado", "Itaquiraí",
           "Bataiporã", "Iguatemi", "Sete Quedas"],
}

# Places outside Brazil (no IBGE mesh): name, lon, lat
FOREIGN = [
    ("Ciudad del Este", -54.61, -25.51), ("Hernandarias", -54.64, -25.40),
    ("Presidente Franco", -54.61, -25.56), ("Salto del Guairá", -54.30, -24.06),
    ("Minga Guazú", -54.81, -25.48), ("Santa Rita", -55.09, -25.79),
    ("Katueté", -54.75, -24.25), ("Naranjal", -55.18, -25.97),
    ("Puerto Iguazú", -54.57, -25.60), ("Eldorado (AR)", -54.62, -26.40),
    ("Bernardo de Irigoyen", -53.65, -26.25), ("San Pedro (AR)", -54.11, -26.62),
    ("Montecarlo", -54.76, -26.57), ("Wanda", -54.56, -25.97),
    # Paraguay (Alto Paraná, Canindeyú, Itapúa) — approximate town centres
    ("Juan E. O'Leary", -55.38, -25.42), ("Itakyry", -55.13, -24.95), ("Yguazú", -55.00, -25.45),
    ("Juan León Mallorquín", -55.25, -25.38), ("Los Cedrales", -54.73, -25.65),
    ("Santa Rosa del Monday", -54.90, -25.80), ("Domingo Martínez de Irala", -54.70, -25.90),
    ("Ñacunday", -54.77, -26.03), ("San Alberto", -54.95, -24.97), ("Minga Porá", -54.95, -24.88),
    ("Mbaracayú", -54.70, -24.95), ("Tavapy", -55.40, -25.70), ("Iruña", -55.15, -26.15),
    ("La Paloma", -54.87, -24.12), ("Nueva Esperanza", -54.85, -24.53), ("Corpus Christi", -54.95, -24.08),
    ("Ypejhú", -55.46, -23.91), ("Itanará", -55.22, -23.98), ("Puente Kyhá", -54.90, -24.03),
    ("Natalio", -55.12, -26.73), ("María Auxiliadora", -55.27, -26.53), ("Capitán Meza", -55.35, -27.02),
    ("Tomás Romero Pereira", -55.27, -26.50), ("Edelira", -55.35, -26.83), ("Itapúa Poty", -55.33, -26.60),
    # Argentina (Misiones)
    ("Puerto Esperanza", -54.62, -26.02), ("Puerto Libertad", -54.58, -25.92), ("Puerto Piray", -54.71, -26.47),
    ("San Antonio (AR)", -53.73, -26.06), ("Comandante Andresito", -54.04, -25.67), ("Dos de Mayo", -54.65, -27.02),
    ("Aristóbulo del Valle", -54.90, -27.10), ("Jardín América", -55.23, -27.04), ("Puerto Rico (AR)", -55.02, -26.80),
    ("Capioví", -55.06, -26.93), ("San Vicente (AR)", -54.49, -26.99), ("Pozo Azul", -54.33, -26.26),
    ("Colonia Delicia", -54.53, -26.20), ("Garuhapé", -54.90, -26.82), ("Campo Viera", -55.03, -27.33),
]

# Approximate populations (rounded, for ranking only) of the Paraguayan and
# Argentine places above; Brazilian ones come from data/pop-municipios-2019.csv.
FOREIGN_POP = {
    "Ciudad del Este": 300000, "Hernandarias": 80000, "Presidente Franco": 100000,
    "Salto del Guairá": 30000, "Minga Guazú": 90000, "Santa Rita": 35000, "Katueté": 12000,
    "Naranjal": 10000, "Puerto Iguazú": 85000, "Eldorado (AR)": 65000,
    "Bernardo de Irigoyen": 15000, "San Pedro (AR)": 32000, "Montecarlo": 25000, "Wanda": 18000,
    "Juan E. O'Leary": 20000, "Itakyry": 25000, "Yguazú": 20000, "Juan León Mallorquín": 25000,
    "Los Cedrales": 10000, "Santa Rosa del Monday": 15000, "Domingo Martínez de Irala": 8000,
    "Ñacunday": 8000, "San Alberto": 12000, "Minga Porá": 15000, "Mbaracayú": 10000,
    "Tavapy": 8000, "Iruña": 8000, "La Paloma": 7000, "Nueva Esperanza": 8000,
    "Corpus Christi": 12000, "Ypejhú": 7000, "Itanará": 6000, "Puente Kyhá": 6000,
    "Natalio": 15000, "María Auxiliadora": 15000, "Capitán Meza": 10000,
    "Tomás Romero Pereira": 20000, "Edelira": 18000, "Itapúa Poty": 15000,
    "Puerto Esperanza": 20000, "Puerto Libertad": 10000, "Puerto Piray": 10000,
    "San Antonio (AR)": 9000, "Comandante Andresito": 25000, "Dos de Mayo": 15000,
    "Aristóbulo del Valle": 25000, "Jardín América": 25000, "Puerto Rico (AR)": 20000,
    "Capioví": 7000, "San Vicente (AR)": 40000, "Pozo Azul": 10000, "Colonia Delicia": 7000,
    "Garuhapé": 9000, "Campo Viera": 12000,
}
