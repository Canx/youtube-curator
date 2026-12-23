from __future__ import annotations

from datetime import date
from typing import Literal

AgeGroup = Literal["6-9", "10-12", "13-15", "16+"]


def compute_age_from_birthdate(
    birth_date_str: str | None, today: date | None = None
) -> tuple[int | None, AgeGroup | None]:
    """Calcula edad en años y franja de edad a partir de YYYY-MM-DD."""
    if not birth_date_str:
        return None, None
    try:
        born = date.fromisoformat(birth_date_str)
    except ValueError:
        return None, None
    ref = today or date.today()
    years = ref.year - born.year - ((ref.month, ref.day) < (born.month, born.day))
    years = max(0, years)
    if years <= 9:
        group: AgeGroup = "6-9"
    elif years <= 12:
        group = "10-12"
    elif years <= 15:
        group = "13-15"
    else:
        group = "16+"
    return years, group


AGE_PRESETS: dict[str, dict] = {
    "6-9": {
        "label": "Infantil (6–9 años)",
        "toxic_threshold": -1,
        "clickbait_penalty": 2,
        "query_suffix": "para niños",
        "recommended_creators": [
            "Happy Learning Español",
            "Smile and Learn Español",
            "CuriosaMente",
            "Kurzgesagt en español",
            "Dibujar Fácil",
            "Aprende Peque",
            "Cuentos Infantiles Cortos",
            "Ciencia para Niños",
            "Origami Fácil",
            "National Geographic Kids",
        ],
        "category_packs": [
            {
                "name": "Ciencia y Mundo",
                "icon": "🔬",
                "queries": [
                    "experimentos caseros niños",
                    "como se fabrica",
                    "sistema solar niños",
                    "animales asombrosos",
                    "dinosaurios curiosidades",
                ],
            },
            {
                "name": "Creatividad y Destreza",
                "icon": "🎨",
                "queries": [
                    "dibujo facil paso a paso",
                    "origami facil",
                    "magia facil niños",
                    "lego construcciones",
                ],
            },
            {
                "name": "Deporte y Movimiento",
                "icon": "⚽",
                "queries": [
                    "trucos futbol niños",
                    "juegos coordinacion niños",
                    "entrenamiento futbol niños",
                ],
            },
            {
                "name": "Amistad y Emociones",
                "icon": "🤝",
                "queries": [
                    "habilidades sociales niños",
                    "como hacer amigos niños",
                    "inteligencia emocional niños",
                    "empatia cuentos niños",
                    "resolver conflictos niños",
                ],
            },
            {
                "name": "Idiomas (Inglés niños)",
                "icon": "🗣️",
                "queries": [
                    "aprender ingles niños",
                    "cuentos en ingles niños",
                    "vocabulario ingles niños",
                    "canciones ingles niños",
                ],
            },
        ],
        "pillars": [
            ("Ciencia Divertida", "experimentos ciencia", "Naturaleza, animales y experimentos sencillos."),
            ("Espacio y Dinosaurios", "planetas dinosaurios", "Astronomía y prehistoria visual."),
            ("Manualidades y Dibujo", "dibujo facil origami", "Creatividad práctica con las manos."),
            ("Animales y Naturaleza", "curiosidades animales", "Documentales cortos de naturaleza."),
            ("Deporte y Movimiento", "entrenamiento futbol niños", "Actividad física y coordinación."),
            ("Amistad y Emociones", "habilidades sociales empatia", "Hacer amigos, empatía y gestión emocional."),
        ],
        "rules": [
            ("keyword", "skibidi", "toxic", "Contenido brainrot"),
            ("keyword", "brainrot", "toxic", "Contenido brainrot"),
            ("keyword", "terror", "toxic", "Contenido no apto para 6–9"),
            ("keyword", "miedo", "toxic", "Contenido de miedo"),
            ("keyword", "pelea", "toxic", "Agresividad"),
            ("keyword", "broma pesada", "toxic", "Bromas tóxicas"),
            ("keyword", "salseo", "toxic", "Polémica"),
            ("keyword", "casino", "toxic", "Apuestas"),
            ("keyword", "apuestas", "toxic", "Apuestas"),
            ("keyword", "no vas a creer", "toxic", "Clickbait vacío"),
            ("keyword", "educativo", "growth", "Contenido educativo"),
            ("keyword", "experimento", "growth", "Curiosidad científica"),
            ("keyword", "aprende", "growth", "Aprendizaje"),
        ],
    },
    "10-12": {
        "label": "Preadolescente (10–12 años)",
        "toxic_threshold": -2,
        "clickbait_penalty": 2,
        "query_suffix": "",
        "recommended_creators": [
            "CuriosaMente",
            "QuantumFracture",
            "Academia Play",
            "Kurzgesagt en español",
            "Veritasium en español",
            "ExpCaseros",
        ],
        "category_packs": [
            {
                "name": "Ciencia y Experimentos",
                "icon": "🧪",
                "queries": [
                    "experimentos fisica",
                    "como se fabrica",
                    "curiosidades espacio",
                    "experimentos quimica",
                ],
            },
            {
                "name": "Tecnología y Juegos Creativos",
                "icon": "🤖",
                "queries": [
                    "proyectos robotica",
                    "scratch tutorial",
                    "minecraft redstone trucos",
                    "impresion 3d",
                ],
            },
            {
                "name": "Deporte e Historia",
                "icon": "⚽",
                "queries": [
                    "tecnica futbol entrenamiento",
                    "historia en mapas",
                    "civilizaciones antiguas",
                    "dibujo comic facil",
                ],
            },
            {
                "name": "Habilidades Sociales",
                "icon": "🤝",
                "queries": [
                    "como hacer amigos consejos",
                    "como vencer la timidez",
                    "escucha activa comunicacion",
                    "asertividad explicada facil",
                ],
            },
            {
                "name": "Idiomas",
                "icon": "🗣️",
                "queries": [
                    "aprender ingles facil",
                    "ingles con peliculas",
                    "pronunciacion ingles trucos",
                    "aprender frances basico",
                ],
            },
        ],
        "pillars": [
            ("Ciencia y Experimentos", "experimentos fisica", "Cómo funciona el mundo con ejemplos visuales."),
            ("Programación y Robótica", "proyectos robotica", "Lógica, robótica y tecnología creativa."),
            ("Deporte y Técnica", "tecnica futbol entrenamiento", "Mejora técnica y constancia deportiva."),
            ("Historia y Misterios", "historia curiosidades", "Historia entretenida y cultura general."),
            ("Dibujo y Creatividad", "dibujo comic animacion", "Desarrollo artístico y creativo."),
            ("Habilidades Sociales", "habilidades sociales asertividad", "Empatía, conversación y seguridad personal."),
        ],
        "rules": [
            ("keyword", "skibidi", "toxic", "Contenido brainrot"),
            ("keyword", "brainrot", "toxic", "Contenido brainrot"),
            ("keyword", "salseo", "toxic", "Polémica / drama"),
            ("keyword", "pelea", "toxic", "Conflicto / agresividad"),
            ("keyword", "broma pesada", "toxic", "Bromas tóxicas"),
            ("keyword", "casino", "toxic", "Apuestas"),
            ("keyword", "apuestas", "toxic", "Apuestas"),
            ("keyword", "humillado", "toxic", "Clickbait tóxico"),
            ("keyword", "me expulsan", "toxic", "Clickbait sensacionalista"),
            ("keyword", "no vas a creer", "toxic", "Clickbait vacío"),
            ("keyword", "experimento", "growth", "Curiosidad científica"),
            ("keyword", "tutorial", "growth", "Aprendizaje práctico"),
            ("keyword", "documental", "growth", "Contenido en profundidad"),
        ],
    },
    "13-15": {
        "label": "Adolescente (13–15 años)",
        "toxic_threshold": -2,
        "clickbait_penalty": 1,
        "query_suffix": "",
        "recommended_creators": [
            "QuantumFracture",
            "Veritasium en español",
            "Kurzgesagt en español",
            "Date un Vlog",
            "Jaime Altozano",
            "Nate Gentile",
            "Dot CSV",
            "Academia Play",
            "La Hiperactina",
            "La Media Inglesa",
            "Ter",
            "Linguriosa",
            "Derivando",
            "C de Ciencia",
            "Brais Moure",
            "El Robot de Platón",
            "Adictos a la Filosofía",
            "Carisma al Instante",
        ],
        "category_packs": [
            {
                "name": "Deporte y Mentalidad",
                "icon": "⚽",
                "queries": [
                    "analisis tactico futbol",
                    "calistenia principiantes",
                    "mentalidad deportiva",
                    "historia del futbol",
                ],
            },
            {
                "name": "Ingeniería y Tecnología",
                "icon": "🔧",
                "queries": [
                    "como funciona motor",
                    "proyectos arduino",
                    "impresion 3d",
                    "inteligencia artificial explicada",
                ],
            },
            {
                "name": "Ciencia con Gancho",
                "icon": "🌌",
                "queries": [
                    "paradojas fisica",
                    "agujeros negros",
                    "experimentos quimica",
                    "curiosidades cerebro",
                ],
            },
            {
                "name": "Pensamiento Crítico y Hábitos",
                "icon": "🧠",
                "queries": [
                    "sesgos cognitivos",
                    "tecnicas de estudio",
                    "educacion financiera jovenes",
                    "como hablar en publico",
                ],
            },
            {
                "name": "Historia y Mundo",
                "icon": "🌍",
                "queries": [
                    "historia en mapas",
                    "curiosidades historia",
                    "geopolitica explicada",
                ],
            },
            {
                "name": "Creatividad (Cine, Música, 3D)",
                "icon": "🎬",
                "queries": [
                    "como se hizo pelicula",
                    "teoria musical",
                    "blender 3d principiantes",
                    "trucos edicion video",
                ],
            },
            {
                "name": "Aventura y Naturaleza",
                "icon": "🏕️",
                "queries": [
                    "supervivencia naturaleza",
                    "documental oceano",
                    "escalada aventura",
                ],
            },
            {
                "name": "Arte de Relacionarse",
                "icon": "🤝",
                "queries": [
                    "habilidades sociales comunicacion",
                    "como conversar mejor",
                    "escucha activa empatia",
                    "asertividad poner limites",
                    "lenguaje corporal comunicacion",
                    "como vencer la timidez",
                    "carisma comunicacion",
                ],
            },
            {
                "name": "Idiomas e Inmersión",
                "icon": "🗣️",
                "queries": [
                    "aprender ingles con series",
                    "pronunciacion ingles real",
                    "expresiones ingles nativo",
                    "historias cortas en ingles",
                    "aprender frances desde cero",
                    "aprender japones basico",
                ],
            },
        ],
        "pillars": [
            ("Ciencia y Espacio", "divulgacion cientifica", "Física, espacio y curiosidades explicadas de forma brutal."),
            ("Tecnología e IA", "tecnologia programacion", "Hardware, programación, robótica e inteligencia artificial."),
            ("Fútbol y Deporte", "analisis tactico futbol", "Táctica, historia deportiva, entrenamiento y mentalidad."),
            ("Historia y Mundo", "historia documental", "Historia visual, geografía y cómo funciona el mundo."),
            ("Música, Cine y Creatividad", "analisis musica cine", "Cómo se crea la música, el cine, diseño y edición."),
            ("Mente y Hábitos", "psicologia sesgos habitos", "Pensamiento crítico, memoria, hábitos y comunicación."),
            ("Arte de Relacionarse", "habilidades sociales comunicacion", "Conversación, escucha activa, asertividad y empatía."),
        ],
        "rules": [
            ("keyword", "skibidi", "toxic", "Contenido brainrot"),
            ("keyword", "brainrot", "toxic", "Contenido brainrot"),
            ("keyword", "salseo", "toxic", "Polémica / drama"),
            ("keyword", "pelea", "toxic", "Conflicto / agresividad"),
            ("keyword", "broma pesada", "toxic", "Bromas tóxicas"),
            ("keyword", "casino", "toxic", "Apuestas"),
            ("keyword", "apuestas", "toxic", "Apuestas"),
            ("keyword", "humillado", "toxic", "Clickbait tóxico"),
            ("keyword", "destroza a", "toxic", "Polarización / drama"),
            ("keyword", "me expulsan", "toxic", "Clickbait sensacionalista"),
            ("keyword", "no vas a creer", "toxic", "Clickbait vacío"),
            ("keyword", "macho alfa", "toxic", "Contenido red pill / relaciones tóxicas"),
            ("keyword", "red pill", "toxic", "Contenido red pill / relaciones tóxicas"),
            ("keyword", "trucos para manipular", "toxic", "Manipulación psicológica"),
            ("keyword", "psicologia oscura", "toxic", "Manipulación psicológica"),
            ("keyword", "divulgacion", "growth", "Contenido educativo"),
            ("keyword", "tutorial", "growth", "Aprendizaje práctico"),
            ("keyword", "experimento", "growth", "Curiosidad científica"),
            ("keyword", "documental", "growth", "Contenido en profundidad"),
            ("keyword", "asertividad", "growth", "Habilidades sociales sanas"),
            ("keyword", "escucha activa", "growth", "Habilidades sociales sanas"),
            ("keyword", "empatia", "growth", "Inteligencia emocional"),
        ],
    },
    "16+": {
        "label": "Mayor (16+ años)",
        "toxic_threshold": -2,
        "clickbait_penalty": 1,
        "query_suffix": "",
        "recommended_creators": [
            "Veritasium en español",
            "QuantumFracture",
            "Dot CSV",
            "Jaime Altozano",
            "VisualPolitik",
            "Memorias de Pez",
            "Brais Moure",
        ],
        "category_packs": [
            {
                "name": "Ciencia e Ingeniería",
                "icon": "⚙️",
                "queries": [
                    "ingenieria documental",
                    "paradojas fisica",
                    "computacion cuantica explicada",
                ],
            },
            {
                "name": "Programación y Futuro",
                "icon": "💻",
                "queries": [
                    "proyectos python",
                    "inteligencia artificial explicada",
                    "educacion financiera jovenes",
                    "habitos productividad",
                ],
            },
            {
                "name": "Pensamiento y Geopolítica",
                "icon": "🌍",
                "queries": [
                    "geopolitica explicada",
                    "filosofia estoicismo",
                    "sesgos cognitivos",
                    "entrenamiento fuerza ciencia",
                ],
            },
            {
                "name": "Comunicación y Relaciones",
                "icon": "🤝",
                "queries": [
                    "habilidades sociales comunicacion",
                    "asertividad negociacion",
                    "inteligencia emocional relaciones",
                    "oratoria lenguaje corporal",
                ],
            },
            {
                "name": "Idiomas e Inmersión",
                "icon": "🗣️",
                "queries": [
                    "ingles avanzado pronunciacion",
                    "comprehensible input english",
                    "aprender frances conversacion",
                    "aprender aleman basico",
                ],
            },
        ],
        "pillars": [
            ("Ciencia e Ingeniería", "ingenieria fisica documental", "Ciencia e ingeniería en profundidad."),
            ("Programación e IA", "programacion proyectos ia", "Desarrollo de software, IA y proyectos reales."),
            ("Finanzas y Futuro", "educacion financiera habitos", "Finanzas personales, productividad y orientación."),
            ("Pensamiento Crítico", "filosofia psicologia geopolitica", "Análisis riguroso y pensamiento independiente."),
            ("Deporte y Salud", "entrenamiento fuerza ciencia", "Salud y deporte basados en evidencia."),
        ],
        "rules": [
            ("keyword", "salseo", "toxic", "Polémica vacía"),
            ("keyword", "casino", "toxic", "Apuestas"),
            ("keyword", "apuestas", "toxic", "Apuestas"),
            ("keyword", "hazte rico rapido", "toxic", "Estafa / vendehúmos"),
            ("keyword", "destroza a", "toxic", "Polarización"),
            ("keyword", "humillado", "toxic", "Clickbait tóxico"),
            ("keyword", "divulgacion", "growth", "Divulgación"),
            ("keyword", "documental", "growth", "Profundidad"),
            ("keyword", "analisis", "growth", "Pensamiento crítico"),
        ],
    },
}


def get_age_preset(age_group: str) -> dict:
    return AGE_PRESETS.get(age_group, AGE_PRESETS["13-15"])
