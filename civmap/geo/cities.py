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
]
