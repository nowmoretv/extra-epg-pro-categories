import urllib.request
import xml.etree.ElementTree as ET
import os
import gzip
import base64
import copy
from datetime import datetime, timedelta, timezone

# ==============================================================================
# CONFIGURACIÓN
# ==============================================================================

# Función auxiliar para decodificar en memoria
def _dec(b64_str):
    return base64.b64decode(b64_str.encode('utf-8')).decode('utf-8')

FUENTES_XML = {
    "Principal": _dec("aHR0cHM6Ly93d3cub3Blbi1lcGcuY29tL2dlbmVyYXRlL0NtTVlQYWI0RVkueG1sLmd6"),
    "Principal 2": _dec("aHR0cHM6Ly93d3cub3Blbi1lcGcuY29tL2dlbmVyYXRlLzYzVzlnZ2hOYWsueG1sLmd6"),
    "Principal scraper": _dec("aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL25vd21vcmV0di9leHRyYS1lcGctc2NyYXBlci9yZWZzL2hlYWRzL21haW4vZXBnLnhtbA=="),
    "Pluto TV ES": _dec("aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL21hdHRodWlzbWFuL2kubWpoLm56L3JlZnMvaGVhZHMvbWFzdGVyL1BsdXRvVFYvZXMueG1s"),
    "Samsung TV ES": _dec("aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL21hdHRodWlzbWFuL2kubWpoLm56L3JlZnMvaGVhZHMvbWFzdGVyL1NhbXN1bmdUVlBsdXMvZXMueG1s"),
    "Plex MX": _dec("aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL21hdHRodWlzbWFuL2kubWpoLm56L3JlZnMvaGVhZHMvbWFzdGVyL1BsZXgvbXgueG1s"),
    "Plex US": _dec("aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL21hdHRodWlzbWFuL2kubWpoLm56L3JlZnMvaGVhZHMvbWFzdGVyL1BsZXgvdXMueG1s"),
    "Spain": _dec("aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL2RhdmlkbXVtYS9FUEdfZG9ibGVNL3JlZnMvaGVhZHMvbWFzdGVyL2d1aWFpcHR2LnhtbA=="),
    "USA": "https://iptv-epg.org/files/epg-us.xml",
    "Telemundo Satellite Feed EPGpw": "https://epg.pw/api/epg.xml?lang=en&timezone=RXVyb3BlL01hZHJpZA%3D%3D&date=20261108&channel_id=464962",
    "Telemundo Satellite Feed Pacific EPGpw": "https://epg.pw/api/epg.xml?lang=en&timezone=RXVyb3BlL01hZHJpZA%3D%3D&date=20261108&channel_id=465086",
    "EPG manual propia": _dec("aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL25vd21vcmV0di9leHRyYS1lcGctbWFudWFsL3JlZnMvaGVhZHMvbWFpbi9lcGdfbWFudWFsLnhtbA=="),
    "Siguiente lista": "https://"
}

# ==============================================================================
# LIMPIEZA DE ETIQUETAS POR CATEGORÍA
# Define qué etiquetas eliminar de <programme> para aligerar el XML.
# Si pones una lista vacía [], se conserva todo.
# ==============================================================================

ETIQUETAS_LIMPIEZA = {
    "deportes": ["category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "cine": ["category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "entretenimiento": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "nacionales": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "regionales": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "locales": ["category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "europa_occidental": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "europa_central": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "europa_oriental": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "norteamerica": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "centroamerica": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "sudamerica": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "asia": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "africa": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "oceania": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"],
    "otros": ["desc", "category", "date", "episode-num", "icon", "credits", "rating", "series-id", "star-rating", "sub-title"]
}

# Etiquetas a eliminar por defecto si una categoría no está en el diccionario anterior
LIMPIEZA_DEFECTO = ["desc", "icon", "episode-num", "series-id"]

# ==============================================================================
# CANALES POR CATEGORÍA
# Estructura: "nombre_archivo": { "ID_ORIGINAL_XML": "ID_NUEVO_DESEADO" }
# ==============================================================================

CATEGORIAS = {
    "deportes": {
        "Onetoro": "Onetoro",
        "LaLiga TV Hypermotion HD": "Hypermotion", #DMUMA
        "LaLigaTVHypermotion.es": "Hypermotion OpB",
        "LaLiga TV Hypermotion 2": "Hypermotion 2", #DMUMA
        "LaLigaTVHypermotion2.es": "Hypermotion 2 OpB",
        "LaLiga TV Hypermotion 3": "Hypermotion 3", #DMUMA
        "LaLigaTVHypermotion3.es": "Hypermotion 3 OpB",
        "DSports.uy": "DSPORTS UY",
        "DSPORTS": "DSPORTS AR DMUMA", #DMUMA
        "DSportsArgentina.uy": "DSPORTS AR",
        "DSports2.uy": "DSPORTS 2 UY",
        "DSPORTS 2": "DSPORTS 2 AR DMUMA", #DMUMA
        "DSportsPlus.uy": "DSPORTS Plus UY",
        "DSPORTS+": "DSPORTS Plus AR DMUMA", #DMUMA
        "SetantaSports1.lt": "Setanta Sports LT",
        "SetantaSports2.lt": "Setanta Sports 2 LT",
        "Setanta Sports.ee": "Setanta Sports EE",
        "Setanta Sports.lv": "Setanta Sports LV",
        "Setanta Sports 2.lv": "Setanta Sports 2 LV",
        "beINSports1.au": "beIN Sports 1 AU",
        "beINSports2.au": "beIN Sports 2 AU",
        "beINSports3.au": "beIN Sports 3 AU",
        "PremierSports1.uk": "Premier Sports UK",
        "PremierSports2.uk": "Premier Sports 2 UK",
        "Espn.ar": "ESPN AR",
        "Espn2.ar": "ESPN 2 AR",
        "Espn3.ar": "ESPN 3 AR",
        "Espn4.ar": "ESPN 4 AR",
        "Espn6.ar": "ESPN 6 AR",
        "EspnPremium.ar": "ESPN Premium AR",
        "ESPN HD.cl": "ESPN CL",
        "ESPN 2.cl": "ESPN 2 CL",
        "ESPN 3.cl": "ESPN 3 CL",
        "ESPN 4.cl": "ESPN 4 CL",
        "ESPN 5.cl": "ESPN 5 CL",
        "ESPN 6.cl": "ESPN 6 CL",
        "ESPN 7.cl": "ESPN 7 CL",
        "ESPN Premium.cl": "ESPN Premium CL",
        "ESPN.co": "ESPN CO",
        "ESPN 2.co": "ESPN 2 CO",
        "ESPN 3.co": "ESPN 3 CO",
        "ESPN 4.co": "ESPN 4 CO",
        "ESPN 5.co": "ESPN 5 CO",
        "ESPN 6 HD.co": "ESPN 6 CO",
        "ESPN 7 HD.co": "ESPN 7 CO",
        "ArenaSport1.hr.scraper": "Arena Sport 1 HR",
        "Arenasport1.hr": "Arena Sport 1 HR OpB",
        "ArenaSport2.hr.scraper": "Arena Sport 2 HR",
        "Arenasport2.hr": "Arena Sport 2 HR OpB",
        "ArenaSport3.hr.scraper": "Arena Sport 3 HR",
        "Arenasport3.hr": "Arena Sport 3 HR OpB",
        "ArenaSport4.hr.scraper": "Arena Sport 4 HR",
        "Arenasport4.hr": "Arena Sport 4 HR OpB",
        "ArenaSport5.hr.scraper": "Arena Sport 5 HR",
        "Arenasport5.hr": "Arena Sport 5 HR OpB",
        "ArenaSport6.hr.scraper": "Arena Sport 6 HR",
        "Arenasport6.hr": "Arena Sport 6 HR OpB",
        "ArenaSport7.hr.scraper": "Arena Sport 7 HR",
        "Arenasport7.hr": "Arena Sport 7 HR OpB",
        "ArenaSport8.hr.scraper": "Arena Sport 8 HR",
        "Arenasport8.hr": "Arena Sport 8 HR OpB",
        "ArenaSport9.hr.scraper": "Arena Sport 9 HR",
        "Arenasport9.hr": "Arena Sport 9 HR OpB",
        "ArenaSport10.hr.scraper": "Arena Sport 10 HR",
        "Arenasport10.hr": "Arena Sport 10 HR OpB",
        "TNTSports1.uk": "TNT Sports 1 UK",
        "TNTSports2.uk": "TNT Sports 2 UK",
        "TNTSports3.uk": "TNT Sports 3 UK",
        "TNTSports4.uk": "TNT Sports 4 UK",
        "TNTSports5.uk": "TNT Sports 5 UK",
        "Nova Sport 1 HD.cz": "Nova Sport 1 CZ",
        "Nova Sport 2 HD.cz": "Nova Sport 2 CZ",
        "CBS Sports Network USA (643).us": "CBS Sports",
        "Go3SportOpen.lt": "Go3 Sport Open LT",
        "Go3 Sport Open.lv": "Go3 Sport Open LV",
        "Polsat Sport 1.pl": "Polsat Sport 1",
        "TSN1HD.ca": "TSN 1",
        "TSN2HD.ca": "TSN 2",
        "TSN3HD.ca": "TSN 3",
        "TSN4HD.ca": "TSN 4",
        "TSN5HD.ca": "TSN 5",
        "SportdigitalFUSSBALL.de": "SportDigital Fussball",
        "SporTV.br": "sportv BR",
        "SporTV2.br": "sportv 2 BR",
        "SporTV3.br": "sportv 3 BR",
        "Tipik.be": "RTBF Tipik",
        "Fox Deportes (655).us": "FOX Deportes",
        "Fox Sports 1 (652).us": "FS1",
        "Fox Sports 2 (651).us": "FS2",
        "Eurosport 1 HD": "Eurosport 1 ES", #DMUMA
        "Eurosport1.es": "Eurosport 1 ES OpB",
        "Eurosport 2": "Eurosport 2 ES", #DMUMA
        "Eurosport2.es": "Eurosport 2 ES OpB",
        "Eurosport 1 HD.sk": "Eurosport 1 SK",
        "Eurosport 2 HD.sk": "Eurosport 2 SK",
        "Tennis Channel.us": "Tennis Channel",
        "Sport1 HD.sk": "Sport1 SK",
        "Sport2 HD.sk": "Sport2 SK",
        "beIN SPORTS XTRA ñ": "beIN Sports Xtra en espanol", #DMUMA
        "beINSPORTS1.fr": "beIN Sports 1 FR",
        "beINSPORTS2.fr": "beIN Sports 2 FR",
        "beINSPORTS3.fr": "beIN Sports 3 FR",
        "beINSPORTSMAX4.fr": "beIN Sports 4 FR",
        "beINSPORTSMAX5.fr": "beIN Sports 5 FR",
        "beINSPORTSMAX6.fr": "beIN Sports 6 FR",
        "beINSPORTSMAX7.fr": "beIN Sports 7 FR",
        "beINSPORTSMAX8.fr": "beIN Sports 8 FR",
        "beINSPORTSMAX9.fr": "beIN Sports 9 FR",
        "beINSPORTSMAX10.fr": "beIN Sports 10 FR",
        "PAY TV FOX.mx": "FOX MX",
        "FOX SPORTS.mx": "Fox Sports MX",
        "FOX SPORTS 2.mx": "Fox Sports 2 MX",
        "FOX SPORTS 3.mx": "Fox Sports 3 MX",
        "FOX SPORTS PREMIUM.mx": "Fox Sports Premium MX",
        "Sport1Baltic.lt": "Sport1 Baltic",
        "Sport2Baltic.lt": "Sport2 Baltic",
        "Sport4.lt": "Sport4 LT"
    },
    "cine": {
        "Somos Cine": "Somos Cine",
        "Cine Español (Rakuten TV)": "Rakuten Cine Espanol",
        "8madrid TV": "8madrid TV",
        "AXN HD": "AXN", #DMUMA
        "AXN.es": "AXN OpB",
        "AXN Movies HD": "AXN Movies", #DMUMA
        "AXNMovies.es": "AXN Movies OpB",
        "Pelis Top (Rakuten TV)": "Rakuten Pelis Top", #DMUMA
        "5f1ac1f1b66c76000790ef27": "Pluto Cine Estelar",
        "Películas de Acción (Rakuten TV)": "Rakuten Accion", #DMUMA
        "5f1ac2591dd8880007bb7d6d": "Pluto Accion",
        "Sony One Hits Acción": "Sony One Accion", #DMUMA
        "68d566603d3a9580eb461251": "Paramount Network de Pluto",
        "676e7b4a4bd636000819c6a7": "Pluto Sensacine TV",
        "Multicine atresplayer": "Atresplayer Multicine", #DMUMA
        "Películas de Drama (Rakuten TV)": "Rakuten Drama", #DMUMA
        "5f1ac947dcd00d0007937c08": "Pluto Drama",
        "Thrillers (Rakuten TV)": "Rakuten Thrillers", #DMUMA
        "5f1ac8a87cd38d000745d7cf": "Pluto Thrillers",
        "60cc807324d60a0007708dc8": "Pluto Cine de autor",
        "61373bb45168fe000773eecd": "Pluto Clasico",
        "6385e82900ab2e000768a058": "Pluto Western",
        "6267d4d1fb694f0007a6af0e": "Pluto Horror",
        "66b0dfa1d512590008bfa7fd": "Pluto Gore and slasher",
        "65ce480a78df2200131c597b": "Pluto Psycho",
        "Comedia (Rakuten TV)": "Rakuten Comedia", #DMUMA
        "5f1ac8099c49f600076579b2": "Pluto Comedia",
        "5f1abce155a03d0007718834": "Pluto Comedia Made in Spain",
        "Sony One Hits Comedia": "Sony One Comedia", #DMUMA
        "655b5d865812e80008843bd1": "Pluto Comedias romanticas",
        "Películas Románticas (Rakuten TV)": "Rakuten Romantico", #DMUMA
        "5f1ac9a2d3611d0007a844bb": "Pluto Romantico",
        "En Familia (Rakuten TV)": "Rakuten En Familia" #DMUMA
    },
    "entretenimiento": {
        "5f1acdaa8ba90f0007d5e760": "Pluto Cocina",
        "608049aefa2b8ae93c2c3a63-65cd2cf397fb4731f54ecae7": "Tastemade en espanol",  #PlexMX
        "690dd10a37b131228d76d5b1": "El Mueble",
        "64db2e0835425100080f2f5a": "Pluto Diseno",
        "65786abdb3801200084c593a": "Pluto Homeful",
        "NestingTV.es": "Nesting TV",
        "6a1610bebdf296985fd95603-5f0641d3e8ffda004033b16e": "The Design Network", #PlexUS
        "622f42b831233300078658cc": "Ciudadanos por el mundo",
        "Dviaje": "DViaje", #DMUMA
        "ES26000025M": "Hola Play", #SamsungES
        "61922be835f3910007fc58f6": "En el punto de mira",
        "Equipo de investigación": "Equipo de investigacion",
        "604f8125c6669b00077f7699": "Wipeout",
        "Cuéntame": "Cuentame como paso", #DMUMA
        "Aquí no hay quién viva": "Aqui no hay quien viva", #DMUMA
        "FoQ": "Fisica o quimica",
        "683457aebbc703dfd45a89eb": "Merli",
        "65b91e530d9ab40008340d8d": "Al salir de clase",
        "657868a7a620e30008fdbfeb": "Embrujadas",
        "628751bb7154a40007168843": "South Park",
        "Mr Bean Animated": "Mr Bean Animated", #DMUMA
        "Kidz": "Kidz Atresplayer", #DMUMA
        "685a996c7c4f2ad40cb4f276": "Dragon Ball",
        "680ba8992472a7200a183eb5": "One Piece",
        "683457e5f59cc6a13212fce4": "Lupin 3rd",
        "629a066860ef810008267b70": "Detective Conan",
        "63c69c87808b740007599fe1": "Erase una vez",
        "Inquietos atresplayer": "Inquietos Atresplayer", #DMUMA
        "Flooxer": "Flooxer Atresplayer", #DMUMA
        "60218baa464ef900073168c1": "Empenos a lo bestia",
        "RekTV": "REK TV"
    },
    "nacionales": {
        "La 1 HD": "La 1", #DMUMA
        "LA1.es": "La 1 OpB",
        "La 1 Cataluña": "La 1 Catalunya", #DMUMA
        "La 1 Canarias": "La 1 Canarias", #DMUMA
        "La 2": "La 2", #DMUMA
        "La2.es": "La 2 OpB",
        "La 2 Cataluña": "La 2 Cat", #DMUMA
        "La 2 Canarias": "La 2 Canarias", #DMUMA
        "Teledeporte": "Teledeporte", #DMUMA
        "24 Horas": "Canal 24 Horas", #DMUMA
        "24 horas Cataluña": "Canal 24 Horas Catalunya", #DMUMA
        "24 horas Canarias": "Canal 24 Horas Canarias", #DMUMA
        "Clan": "Clan", #DMUMA
        "TRECE": "TRECE", #DMUMA
        "El Toro TV": "El Toro TV", #DMUMA
        "Distrito TV": "Distrito TV", #DMUMA
        "CanalParlamento.es": "Canal Parlamento",
        "67517fae5534bb0008187997": "Actualidad 360",
        "ESBC39000033J": "El Pais TV", #SamsungES
        "ESBC1400001L8": "El Confidencial", #SamsungES
        "Negocios TV": "Negocios TV", #DMUMA
        "EuroNews": "Euronews en espanol", #DMUMA
        "France24.es": "France24 en espanol",
        "DW.es": "DW en espanol",
        "RussiaToday.ar": "RT en espanol",
        "CNN en Español": "CNN en espanol", #DMUMA
        "CnnenEspañol.ar": "CNN en espanol OpB",
        "CGTN Español": "CGTN Espanol", #DMUMA
        "CGTNEspanol.es": "CGTN Espanol OpB",
        "NHK WORLD": "NHK World Espanol"
    },
    "regionales": {
        "etb1": "ETB 1", #DMUMA
        "etb2": "ETB 2", #DMUMA
        "etb1ON": "ETB 1 On", #DMUMA
        "etb2ON": "ETB 2 On", #DMUMA
        "TV3": "TV3", #DMUMA
        "TV3CAT Catalunya": "TV3 CAT", #DMUMA
        "3CatInfo": "3cat Info", #DMUMA
        "El 33 Catalunya": "El 33", #DMUMA
        "SX3": "Super3", #DMUMA
        "Esport 3": "Esport3", #DMUMA
        "TVG": "TVG", #DMUMA
        "TVG Europa HD": "TVG Europa", #DMUMA
        "TVG2": "TVG 2", #DMUMA
        "Canal Sur HD": "Canal Sur", #DMUMA
        "Canal Sur Andalucía": "Canal Sur Andalucia", #DMUMA
        "Andalucía TV": "Andalucia TV", #DMUMA
        "Telemadrid": "Telemadrid", #DMUMA
        "La Otra": "LaOtra", #DMUMA
        "À Punt": "A Punt", #DMUMA
        "La Ocho Mediterráneo": "La 8 Mediterraneo", #DMUMA
        "TV Canaria": "TV Canaria", #DMUMA
        "CMM TV": "CMM TV", #DMUMA
        "IB3 TV Illes Balears": "IB3 Global", #DMUMA
        "Canal Extremadura": "Canal Extremadura", #DMUMA
        "Canal Extremadura SAT": "Canal Extremadura Sat", #DMUMA
        "Aragón TV": "Aragon TV", #DMUMA
        "Aragón TV Internacional": "Aragon TV Int", #DMUMA
        "TPA7 Asturias": "TPA 7", #DMUMA
        "TPA8 Asturias": "TPA 8", #DMUMA
        "Popular TV Cantabria": "Popular TV Cantabria", #DMUMA
        "La 7 Murcia": "7RM", #DMUMA
        "Popular TV Región de Murcia": "Popular TV Murcia", #DMUMA
        "La 7 CyL": "CyL 7", #DMUMA
        "La 8 Valladolid": "La 8 Valladolid", #DMUMA
        "Navarra TV": "Navarra Television", #DMUMA
        "Navarra TV 2": "Navarra Television 2", #DMUMA
        "TVR Rioja": "TVR Rioja", #DMUMA
        "TV Melilla": "TV Melilla", #DMUMA
        "Bon Dia TV": "Bon Dia TV", #DMUMA
        "ATV Andorra Televisión": "Andorra Televisio" #DMUMA
    },
    "locales": {
        "GuadaTV Manual": "GuadaTV OpM",
        "Alcarria TV Manual": "Alcarria TV OpM",
        "Imas TV Manual": "Imas TV OpM",
        "Miguelturra TV Manual": "Miguelturra TV OpM",
        "Canal 2000 Manual": "Canal 2000 OpM",
        "Teletoledo Manual": "Teletoledo OpM",
        "Vision 6 Manual": "Vision 6 OpM",
        "Canal 4 Mancha Centro Manual": "Canal 4 Mancha Centro OpM",
        "TV Hellin Manual": "TV Hellin OpM",
        "MiBit Almansa TV Manual": "MiBit Almansa TV OpM",
        "7TV Andalucia Manual": "7TV Andalucia OpM",
        "7TV Sevilla Manual": "7TV Sevilla OpM",
        "PTV Sevilla Manual": "PTV Sevilla OpM",
        "7TV Aljarafe Manual": "7TV Aljarafe OpM",
        "Canal Malaga Manual": "Canal Malaga OpM",
        "7TV Malaga Manual": "7TV Malaga OpM",
        "PTV Malaga Manual": "PTV Malaga OpM",
        "Marbella TV Manual": "Marbella TV OpM",
        "M95 Manual": "M95 OpM",
        "Torremolinos TV Manual": "Torremolinos TV OpM",
        "Fuengirola TV Manual": "Fuengirola TV OpM",
        "Estepona TV Manual": "Estepona TV OpM",
        "Mijas TV Manual": "Mijas TV OpM",
        "Alhaurin TV Manual": "Alhaurin TV OpM",
        "Canal Coin Manual": "Canal Coin OpM",
        "TVM Cordoba Manual": "TVM Cordoba OpM",
        "7TV Cordoba Manual": "7TV Cordoba OpM",
        "PTV Cordoba Manual": "PTV Cordoba OpM",
        "7TV Jaen Manual": "7TV Jaen OpM",
        "Canal 45 Jaen Manual": "Canal 45 Jaen OpM",
        "Diez TV Ubeda Manual": "Diez TV Ubeda OpM",
        "Diez TV Andujar Manual": "Diez TV Andujar OpM",
        "Diez TV Las Villas Manual": "Diez TV Las Villas OpM",
        "7TV Linares Manual": "7TV Linares OpM",
        "PTV Linares Manual": "PTV Linares OpM",
        "9 La Loma Manual": "9 La Loma OpM",
        "Interalmeria Manual": "Interalmeria OpM",
        "7TV Almeria Manual": "7TV Almeria OpM",
        "PTV Almeria Manual": "PTV Almeria OpM",
        "Almeria 24h TV Manual": "Almeria 24h TV OpM",
        "Almeria TV Manual": "Almeria TV OpM",
        "7TV Cadiz Manual": "7TV Cadiz OpM",
        "7TV Jerez Manual": "7TV Jerez OpM",
        "7TV Arcos Manual": "7TV Arcos OpM",
        "Onda Algeciras Manual": "Onda Algeciras OpM",
        "7TV Algeciras Manual": "7TV Algeciras OpM",
        "Canal San Roque Manual": "Canal San Roque OpM",
        "Canal Costa Noroeste Manual": "Canal Costa Noroeste OpM",
        "7TV San Fernando Manual": "7TV San Fernando OpM",
        "SalTV Manual": "SalTV OpM",
        "7TV Rota Manual": "7TV Rota OpM",
        "8 Sierra de Cadiz Manual": "8 Sierra de Cadiz OpM",
        "8 Chiclana Manual": "8 Chiclana OpM",
        "8 La Janda Manual": "8 La Janda OpM",
        "Tuya La Janda TV Manual": "Tuya La Janda TV OpM",
        "Teleonuba Manual": "Teleonuba OpM",
        "CanalCosta Manual": "CanalCosta OpM",
        "Condavision Manual": "Condavision OpM",
        "Cartaya TV Manual": "Cartaya TV OpM",
        "TG7 Granada Manual": "TG7 Granada OpM",
        "7TV Granada Manual": "7TV Granada OpM",
        "PTV Granada Manual": "PTV Granada OpM",
        "TeleGranada Manual": "TeleGranada OpM",
        "Telemotril Manual": "Telemotril OpM",
        "Name": "Name OpM",
        "Name": "Name OpM"
    },
    "europa_occidental": {
        "TVEInternacional.es": "TVE Internacional",
        "TVEi.pt": "TVE Internacional 2",
        "RTP 1 HD.pt": "RTP1",
        "RTP 2 HD.pt": "RTP2",
        "RTP 3 HD.pt": "RTP3",
        "RTPM.pt": "RTP Mundo",
        "TVI HD.pt": "TVI PT",
        "VMAISTVI.pt": "Vmais",
        "TVI Reality HD.pt": "TVI Reality",
        "CNN Portugal HD.pt": "CNN Portugal",
        "SIC HD.pt": "SIC",
        "SICR.pt": "SIC Replay",
        "SIC Notícias HD.pt": "SIC Noticias",
        "Porto Canal HD.pt": "Porto Canal",
        "BBCOne.uk": "BBC One",
        "BBCTwo.uk": "BBC Two",
        "ITV1London.uk": "ITV1",
        "Channel4.uk": "Channel 4",
        "5.uk": "Channel 5",
        "BBCNews.uk": "BBC News",
        "ITVQuiz.uk": "ITV Quiz",
        "5Star.uk": "5STAR",
        "5Action.uk": "5ACTION",
        "GBNews.uk": "GB News",
        "QVC.uk": "QVC",
        "QVCBeauty.uk": "QVC Beauty",
        "QVCStyle.uk": "QVC Style",
        "QVCExtra.uk": "QVC Extra",
        "TG4.ie": "TG4",
        "RUV.is": "RUV",
        "RUV2.is": "RUV 2",
        "TF1.fr": "TF1",
        "France2.fr": "France 2",
        "M6.fr": "M6",
        "CStar.fr": "CSTAR",
        "W9.fr": "W9",
        "LEquipe.fr": "LEquipe",
        "T18.fr": "T18",
        "RMCDecouverte.fr": "RMC Decouverte",
        "RMCSTORY.fr": "RMC Story",
        "RMCLife.fr": "RMC Life",
        "TV5Monde.fr": "TV5MONDE Europe",
        "FranceInfo.fr": "franceinfo",
        "LCI.fr": "LCI",
        "CNews.fr": "CNEWS",
        "BFMTV.fr": "BFM TV",
        "France24.fr": "France24",
        "France24English.fr": "France24 English",
        "France24Arabic.fr": "France24 Arabic",
        "Rai1.it": "RAI 1",
        "Rai2.it": "RAI 2",
        "Rai3.it": "RAI 3",
        "Canale5.it": "Canale 5",
        "Italia1.it": "Italia 1",
        "Rai News.it": "RAI News 24",
        "QVC.it": "QVC IT",
        "ONE HD.mt": "One MT"
    },
    "europa_central": {
        "DasErste.de": "Das Erste",
        "ZDF.de": "ZDF",
        "BRFernsehenNord.de": "BR Nord",
        "BRFernsehenSued.de": "BR Sud",
        "hrfernsehen.de": "hrfernsehen",
        "NDRHamburg.de": "NDR Fernsehen",
        "SRFernsehen.de": "SR Fernsehen",
        "MDRSachsen.de": "MDR Fernsehen",
        "SWRBadenWuerttemberg.de": "SWR Fernsehen",
        "WDRFernsehen.de": "WDR Fernsehen",
        "KiKA.de": "KiKA",
        "ARDalpha.de": "ARD alpha",
        "tagesschau24.de": "tagesschau24",
        "ZDFinfo.de": "ZDFinfo",
        "ZDFneo.de": "ZDFneo",
        "ARTE.de": "arte DE",
        "RTL.de": "RTL DE",
        "SAT1.de": "SAT1",
        "SAT1GOLD.de": "SAT1 Gold",
        "KabelEins.de": "kabel eins",
        "KabelEinsDoku.de": "kabel eins Doku",
        "sixx.de": "sixx",
        "ProSieben.de": "ProSieben",
        "ProSiebenMAXX.de": "Pro7 MAXX",
        "WELT.de": "WELT",
        "HSE.de": "HSE 24",
        "HSEExtra.de": "HSE Extra",
        "QVC.de": "QVC DE",
        "QVC2.de": "QVC Zwei DE",
        "BigBrotherClassics.de": "Big Brother Classics",
        "ALEXBerlin.de": "ALEX Berlin",
        "AllgaeuTV.de": "Allgau TV",
        "altenburgtv.de": "Altenburg TV",
        "augsburgtv.de": "Augsburg TV",
        "BadenTV.de": "Baden TV",
        "FrankenFernsehen.de": "Franken Fernsehen",
        "MDF1Fernsehen.de": "MDF1 Fernsehen",
        "muenchentv.de": "Munchen TV",
        "NiederbayernTVDeggendorfStraubing.de": "Niederbayern TV Deggendorf",
        "NiederbayernTVLandshut.de": "Niederbayern TV Landshut",
        "NiederbayernTVPassau.de": "Niederbayern TV Passau",
        "OberpfalzTV.de": "Oberpfalz TV",
        "RegioTV.de": "Regio TV",
        "RFO.de": "RFO Regionalfernsehen Oberbayern",
        "SACHSENeins.de": "SACHSENeins",
        "salvetv.de": "Salve TV",
        "SRF.de": "SRF Sudthuringer Regionalfernsehen",
        "STUDIO47.de": "Studio 47",
        "tvingolstadt.de": "TV Ingolstadt",
        "TVMainfranken.de": "TV Mainfranken",
        "TVOberfranken.de": "TV Oberfranken ",
        "TVAOstbayern.de": "TVA Regensburg",
        "TVMittelrhein.de": "TV Mittelrhein",
        "SRF 1.ch": "SRF 1",
        "SRF zwei.ch": "SRF Zwei",
        "SRF info.ch": "SRF Info",
        "RTS 1.ch": "RTS 1",
        "RTS 2.ch": "RTS 2",
        "RSILA1.ch": "RSI LA 1",
        "RSILA2.ch": "RSI LA 2",
        "TVM3.ch": "TVM3",
        "Tele 1.ch": "Tele 1",
        "Tele Bärn.ch": "Tele Barn",
        "TeleZüri.ch": "Telezuri",
        "Tele M1.ch": "Tele M1",
        "TVO.ch": "TVO CH",
        "Telebasel.ch": "Telebasel",
        "Tele Bielingue.ch": "Tele Bielingue",
        "Canal 9.ch": "Canal 9 CH",
        "Léman Bleu Télévision.ch": "Leman Bleu",
        "Canal Alpha JU.ch": "Canal Alpha",
        "CARAC 1.ch": "carac1",
        "CARAC 2.ch": "carac2",
        "CARAC 3.ch": "carac3",
        "CARAC 4.ch": "carac4",
        "CARAC 5.ch": "carac5",
        "ORF1.at": "ORF 1",
        "ORF2.at": "ORF 2",
        "ORFIII.at": "ORF III",
        "W24.at": "W24",
        "TirolTV.at": "Tirol TV",
        "VRT1.be": "VRT 1",
        "CANVAS.be": "VRT Canvas",
        "Ketnet.be": "VRT Ketnet",
        "LaUne.be": "RTBF La Une",
        "Tipik.be": "RTBF Tipik",
        "LaTrois.be": "RTBF La Trois",
        "RTLtvi.be": "RTL-TVI",
        "BelRTLHD.be": "bel-RTL",
        "Bx1.be": "bx1",
        "TVLimburg.be": "TV Limburg",
        "ATV.be": "ATV BE",
        "WTV.be": "WTV BE",
        "TrendsZ.be": "Trends Z BE",
        "TrendsZFR.be": "Trends Z FR",
        "NoTele.be": "Notele",
        "TeleMB.be": "Tele MB",
        "TeleSambre.be": "Telesambre",
        "MaTele.be": "Matele",
        "TVLux.be": "tvlux",
        "rtl.lu": "RTL LU",
        "rtl2.lu": "RTL Zwee LU",
        "rtlletze1.lu": "RTL Letzebuerg LU",
        "rtlletze2.lu": "RTL Letzebuerg 2 LU",
        "RTL9.fr": "RTL9 FR",
        "aparttv.lu": "apart TV",
        "NPO1.nl": "NPO 1",
        "NPO2.nl": "NPO 2",
        "NPO3.nl": "NPO 3",
        "BVN.nl": "bvn",
        "1Twente.nl": "1Twente",
        "AT5.nl": "AT5",
        "L1TV.nl": "L1mburg TV",
        "NHNieuws.nl": "NH Nieuws",
        "AssenTV.nl": "Omroep Assen",
        "OmroepBrabant.nl": "Omroep Brabant",
        "OmroepFlevoland.nl": "Omroep Flevoland",
        "OmroepGelderland.nl": "Omroep Gelderland",
        "TVWest.nl": "Omroep West",
        "RTVWest.nl": "Omroep West OpB",
        "OmroepZeeland.nl": "Omroep Zeeland",
        "RTVDrenthe.nl": "RTV Drenthe",
        "RTVNoord.nl": "RTV Noord",
        "RTVOost.nl": "RTV Oost",
        "RTVRijnmond.nl": "RTV Rijnmond",
        "RTVUtrecht.nl": "RTV Utrecht",
        "DR1.dk": "DR 1",
        "TV2Bornholm.dk": "TV2 Bornholm",
        "NRK1.no": "NRK 1",
        "TVOestfold.no": "TV Ostfold",
        "SVT1.se": "SVT 1",
        "YleTV1.fi": "YLE TV1",
        "YleTV2.fi": "YLE TV2",
        "YleTeemaAndFem.fi": "YLE Teema",
        "MTV3.fi": "mtv3 FI",
        "Nelonen.fi": "Nelonen",
        "MTVSub.fi": "mtvSub FI",
        "TV5.fi": "TV5 FI",
        "Liv.fi": "Liv FI",
        "Jim.fi": "Jim FI",
        "Kutonen.fi": "Kutonen FI",
        "MTVAva.fi": "mtvAVA FI",
        "Hero.fi": "Hero FI",
        "Frii.fi": "Frii FI",
        "Eveo.fi": "Eveo FI"
    },
    "europa_oriental": {
        "ČT1 HD.cz": "CT 1 CZ",
        "ČT2 HD.cz": "CT 2 CZ",
        "ČT 24 HD.cz": "CT 24 CZ",
        "ČT :D / ČT art HD.cz": "CT Decko CZ",
        "ČT Sport HD.cz": "CT Sport CZ",
        "Nova HD.cz": "TV Nova CZ",
        "Prima HD.cz": "Prima CZ",
        "CNN Prima News.cz": "CNN Prima News",
        "Barrandov Krimi.cz": "Barrandov Krimi",
        "Televize Seznam HD.cz": "Televize Seznam",
        "Jihočeská televize.cz": "Jihoceska televize",
        "Polar TV.cz": "TV Polar CZ",
        "TV Brno 1.cz": "TV Brno 1 CZ",
        "ÚTV.cz": "UTV CZ",
        "Current time.cz": "Current Time TV",
        "Jednotka HD.sk": "Jednotka SK",
        "Dvojka HD.sk": "Dvojka SK",
        "24 HD.sk": "STV 24 SK",
        "ŠPORT HD.sk": "STV Sport SK",
        "JOJ HD.sk": "JOJ SK",
        "TV Dolný Kubín.sk": "TV Dolny Kubin",
        "SLO1.si": "TV SLO 1 SI",
        "SLO2.si": "TV SLO 2 SI",
        "SLO3.si": "TV SLO 3 SI",
        "Duna TV (HD).hu": "Duna HU",
        "TV2 (HD).hu": "TV2 HU",
        "RTL (HD).hu": "RTL HU",
        "HRT1.hr": "HRT 1 HR",
        "HRT2.hr": "HRT 2 HR",
        "HRT3.hr": "HRT 3 HR",
        "HRT4.hr": "HRT 4 HR",
        "NOVATV.hr": "Nova TV HR",
        "RTLHR.hr": "RTL HR",
        "RTL2HR.hr": "RTL 2 HR",
        "BHT1.hr": "BHT 1 HR",
        "FederalnaTV.hr": "Federalna TV HR",
        "RTRS.hr": "RTRS TV HR",
        "RTS 1.rs": "RTS 1 RS",
        "Prva srpska televizija.rs": "Prva RS",
        "TVCG 1 HD.me": "TVCG 1 ME",
        "RTSH1.al": "RTSH 1 AL",
        "Vizion+HD.al": "Vizion Plus AL",
        "News24.al": "News 24 AL",
        "МРТ 1 HD.mk": "MRT 1 MK",
        "EPT1.gr": "ERT 1 GR",
        "EPT2.gr": "ERT 2 GR",
        "EPT3.gr": "ERT 3 GR",
        "EPTNews.gr": "ERT News GR",
        "Alpha.gr": "Alpha TV GR",
        "STARChannel.gr": "Star Channel GR",
        "ANT1 HD.cy": "ANT1 CY",
        "SIGMA TV.cy": "Sigma TV CY",
        "TVP 1 HD.pl": "TVP 1 PL",
        "TVP Polonia.pl": "TVP Polonia",
        "TVP Info HD.pl": "TVP Info PL",
        "TVP World.pl": "TVP World PL",
        "Polsat 1.pl": "Polsat 1 PL",
        "Polsat HD.pl": "Polsat PL",
        "Polsat News HD.pl": "Polsat News",
        "Polsat News 2 HD.pl": "Polsat News 2",
        "TV 4 HD.pl": "TV4 PL",
        "4FUN.TV.pl": "4FUN TV PL",
        "TV ASTA HD.pl": "TV ASTA PL",
        "TVR 1.ro": "TVR 1 RO",
        "TVR International.ro": "TVR International RO",
        "TVR 2.ro": "TVR 2 RO",
        "TVR 3.ro": "TVR 3 RO",
        "TVR Info.ro": "TVR Info RO",
        "Kanal D.ro": "Kanal D Romania",
        "Digi 24.ro": "Digi24 RO",
        "БНТ1.bg": "BNT 1 BG",
        "bTV.bg": "bTV BG",
        "NOVA TV.bg": "NOVA BG",
        "TRT 1.tr": "TRT 1 TR",
        "TRT TURK.tr": "TRT Turk",
        "NOW.tr": "Now TR",
        "Kanal D": "Kanal D TR",
        "ATV.tr": "ATV TR",
        "360.tr": "360 TR",
        "TV8.tr": "TV8 TR",
        "TRT HABER.tr": "TRT Haber",
        "TRT WORLD.tr": "TRT World",
        "NTV.tr": "NTV RT",
        "HABERTURK.tr": "Haberturk",
        "TGRT HABER.tr": "TGRT Haber",
        "1 Канал.ge": "1TV GE",
        "Imedi.ge": "Imedi TV GE",
        "FORMULA.ge": "Formula TV GE",
        "Palitra News.ge": "Palitra News",
        "ETV.ee": "Eesti Televisioon",
        "ETV 2.ee": "ETV 2 EE",
        "ETV+.ee": "ETV+ EE",
        "LTV1.lv": "LTV1 LV",
        "Pershyi.ua": "Pershyi UA",
        "1Plus1MARAFON.ua": "1Plus1 Marafon",
        "1Plus1International.ua": "1Plus1 International",
        "Espreso.ua": "Espreso TV UA",
        "5Kanal.ua": "5 Kanal UA",
        "PervyjKanal.ru": "Pervyj Kanal",
        "Rossia1.ru": "Rossiya 1",
        "Rossia24.ru": "Rossiya 24",
        "RTEng.ru": "RT english"
    },
    "norteamerica": {
        "TVE.ar": "TVE Internacional America",
        "TVE Internacional (North And South America).us": "TVE Internacional America 2",
        "ABC (KABC) Los Angeles, CA HD.us": "ABC LA US",
        "ABC (WPVI) Philadelphia, PA HD.us": "ABC6 US",
        "CBS (KCBS) Los Angeles, CA HD.us": "CBS LA US",
        "CW (KVCW) Las Vegas, NV HD.us": "CW LV US",
        "NBC (WNBC) New York, NY HD.us": "NBC NY US",
        "NBC (KNBC) Los Angeles, CA HD.us": "NBC LA US",
        "USA Network HDTV (East).us": "USA Network East US",
        "FOX (WNYW) New York, NY HD.us": "FOX NY US",
        "Telemundo Network (East).us": "Telemundo East US",
        "Telemundo (WSCV) Fort Lauderdale, FL HD.us": "Telemundo 51 Miami US",
        "464962": "Telemundo East US EPGpw",
        "Telemundo (KVEA) Los Angeles, CA HD.us": "Telemundo 52 LA US",
        "465086": "Telemundo West US EPGpw",
        "Telemundo (WKAQ) San Juan, PR HD.us": "Telemundo Puerto Rico",
        "UNIVERSO (East).us": "Universo East US",
        "TNT.us": "TNT US",
        "AMC.us": "AMC US",
        "AWE TV Network HD.us": "AWE US",
        "Travelxp HD.us": "travelxp US",
        "Tastemade.us": "Tastemade US",
        "Game Show Network HDTV (EAST).us": "Game Show Network East US",
        "CNN International North America (205).us": "CNN International",
        "NewsMax TV HD`.us": "Newsmax US",
        "Bloomberg TV USA HD.us": "Bloomberg US",
        "AccuWeather HD.us": "AccuWeather US",
        "QVC.us": "QVC US",
        "QVC2HD.us": "QVC 2 US",
        "QVC3HD.us": "QVC 3 US",
        "CBCNEWSNETWORKHD.ca": "CBC News Network CA",
        "GlobalNewsBC1.ca": "Global News CA",
        "CITYNEWS247TORONTO.ca": "CityNews Toronto",
        "ICIRDI.ca": "Ici RDI",
        "SavoirMedia.ca": "Savoir Media CA",
        "Las Estrellas.mx": "Las Estrellas MX",
        "CanalDeLasEstrellasEuropa.es": "Las Estrellas Europa MX",
        "CanalAztecaUno.mx": "Azteca Uno",
        "Canal5DeMexico.mx": "Canal 5 MX",
        "Azteca7.mx": "Azteca 7",
        "NUEVE.mx": "Nu9ve MX",
        "AztecaInternacional.us": "Azteca Internacional",
        "CanalOnce.mx": "Canal Once MX",
        "CanalOnce.us": "Canal Once Int",
        "Canal6CDMX.mx": "Canal 6 Multimedios",
        "CanalForoTV.mx": "Foro Televisa",
        "ADNNOTICIAS.mx": "ADN Noticias",
        "IMAGENTELEVISION.mx": "Imagen TV MX",
        "CanalTVAztecaCorazon.mx": "Azteca Corazon"
    },
    "centroamerica": {
        "AztecaGuatemala.gt": "TV Azteca Guate",
        "Canal2.sv": "Canal 2 TCS",
        "Canal4.sv": "Canal 4 TCS",
        "Canal6.sv": "Canal 6 TCS",
        "Canal10.sv": "Canal 10 SV",
        "Canal12.sv": "Canal 12 RSM",
        "Canal19.sv": "Canal 19 Megavision",
        "Canal21.sv": "Canal 21 Megavision",
        "Canal5.hn": "Canal 5 El Lider",
        "Canal11.hn": "Canal 11 HN",
        "VTV.hn": "VTV HN",
        "HableComoHabla.hn": "HCH HN",
        "Canal6.cr": "Canal 6 Repretel",
        "CanalMultimedios.cr": "Canal 8 Multimedios",
        "Canal4.cr": "Canal 4 Repretel",
        "Canal2TVN2.pa": "TVN PA",
        "CUBAVISION.ve": "Cubavision",
        "Cubavision.es": "Cubavision Internacional",
        "TELEVISIONJAMAICATVJ.jm": "TVJ JM",
        "Canal5DeRepublicaDominicana.do": "Canal 5 Telemicro",
        "ColorVision.do": "Color Vision DO",
        "Canal15.do": "Digital 15 Telemicro",
        "CBCTV8.bb": "TV8 CBC"
    },
    "sudamerica": {
        "Caracol.co": "Caracol TV",
        "RCN.co": "RCN CO",
        "SenalColombia.co": "Senal Colombia",
        "CanalCapital.co": "Canal Capital CO",
        "CityTV.co": "Citytv CO",
        "NTN24.co": "NTN24 CO",
        "VTV.ve": "VTV VE",
        "VENEVISION.ve": "Venevision",
        "TELESUR.ve": "Telesur VE",
        "VePlusTV.es": "Ve Plus VE",
        "CanalEcuavisa.ec": "Ecuavisa",
        "CanalEcuavisaInternacional.ec": "Ecuavisa Internacional",
        "CanalRTS.ec": "RTS EC",
        "CanalEcuadorTV.ec": "Ecuador TV",
        "TVPeru.pe": "TV Peru",
        "AmericaTelevision.pe": "America TV PE",
        "Latina.pe": "Latina PE",
        "BoliviaTV.bo": "Bolivia TV",
        "RedUno.bo": "Red Uno BO",
        "Bolivision.bo": "Bolivision",
        "TVN.cl": "TVN CL",
        "13C.cl": "Canal 13 CL",
        "T13EnVivo.cl": "T13 CL",
        "Mega.cl": "Mega CL",
        "Chilevision.cl": "Chilevision",
        "CHVNoticias.cl": "CHV Noticias",
        "TVPublica.ar": "TVP AR",
        "ElTrece.ar": "eltrece AR",
        "Telefe.ar": "Telefe AR",
        "America.ar": "America TV AR",
        "NetTV.ar": "Net TV AR",
        "Telemax.ar": "Telemax AR",
        "TN.ar": "Todo Noticias AR",
        "ParaguayTV.py": "Paraguay TV",
        "CanalSNT.py": "SNT PY",
        "Telefuturo.py": "Telefuturo PY",
        "ElTrece.py": "Trece PY",
        "CanalLaTele.py": "Latele PY",
        "C9N.py": "C9N PY",
        "UCL.es": "Union Continental Latinoamerica",
        "Globo.br": "TV Globo BR",
        "RecordTV.br": "Record TV BR",
        "SBT.br": "SBT BR",
        "Band.br": "Band BR",
        "RedeTV.br": "Rede TV Parana"
    },
    "asia": {
        "AlArabiya.ae": "Al Arabiya",
        "SkyNewsArabia.ae": "Sky News Arabia",
        "AlJazeeraEnglish.ae": "Al Jazeera english",
        "AlJazeeraArabic.uk": "Al Jazeera arabic",
        "NDTV24x7.in": "NDTV 24x7",
        "CNA.sg": "CNA Mediacorp",
        "Channel8.sg": "Channel 8 Mediacorp",
        "MetroTV.id": "Metro TV ID",
        "CCTV13.cn": "CCTV13",
        "ABSCBNNewsChannel.sg": "ABS CBN News Channel",
        "KBSWorld.pt": "KBS World",
        "ArirangTV.pt": "Arirang TV",
        "NHKWorldJapan.fr": "NHK World Japan"
    },
    "africa": {
        "Africanews.se": "Africanews",
        "Medi1TV.fr": "Medi1TV Afrique",
        "AlMasriyah.ae": "Al Masriyah",
        "Al24News.ae": "AL24 News"
    },
    "oceania": {
        "ABCNewsNSW.au": "ABC News AU",
        "ABCTVNSW.au": "ABC TV AU",
        "News24.au": "News24 AU"
    },
    "otros": {
        "StingrayClassica.es": "Stingray Classica"
    }
    # Puedes añadir todas las categorías que quieras:
    # "deportes": { "id_original": "id_nuevo" },
    # "series": { "id_original": "id_nuevo" },
}

# ==============================================================================
# LÓGICA DE PROCESAMIENTO Y FILTRADO TEMPORAL
# ==============================================================================

def es_programa_valido(fecha_inicio_str, fecha_limite_inicio, fecha_limite_fin):
    """
    Verifica si el programa entra en la ventana desde hoy a las 00:00:00
    hasta pasado mañana a las 05:59:59.
    """
    try:
        fecha_clean = fecha_inicio_str.split()[0][:14]
        fecha_dt = datetime.strptime(fecha_clean, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        return fecha_limite_inicio <= fecha_dt <= fecha_limite_fin
    except Exception:
        return True

def obtener_arbol_xml(url, archivo_temp):
    headers = {'User-Agent': 'Mozilla/5.0'}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp, open(archivo_temp, 'wb') as out:
        out.write(resp.read())

    if url.endswith('.gz'):
        with gzip.open(archivo_temp, 'rb') as f_in:
            tree = ET.parse(f_in)
    else:
        tree = ET.parse(archivo_temp)
    return tree

def limpiar_programa(programme_elem, tags_a_borrar):
    """
    Elimina los nodos hijos especificados (como <desc>, <icon>, etc.)
    del elemento <programme> para dejarlo lo más ligero posible.
    """
    for tag in tags_a_borrar:
        for nodo in programme_elem.findall(tag):
            programme_elem.remove(nodo)

def generar_epgs_por_categoria():
    canal_a_cat = {}
    arboles_categorias = {}
    canales_agregados = {}

    for cat_nombre, canales in CATEGORIAS.items():
        arboles_categorias[cat_nombre] = ET.Element('tv', generator_info_name=f"EPG - {cat_nombre.capitalize()}")
        canales_agregados[cat_nombre] = set()
        for id_orig, id_nuevo in canales.items():
            if id_orig not in canal_a_cat:
                canal_a_cat[id_orig] = []
            # Guardamos todas las categorías a las que pertenece el canal
            canal_a_cat[id_orig].append((id_nuevo, cat_nombre))

    # --- VENTANA TEMPORAL: Hoy 00:00:00 hasta Pasado Mañana 05:59:59 ---
    ahora_utc = datetime.now(timezone.utc)
    fecha_limite_inicio = ahora_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    fecha_limite_fin = fecha_limite_inicio + timedelta(days=2, hours=5, minutes=59, seconds=59)

    print(f"--> Filtrando programación:")
    print(f"    Desde: {fecha_limite_inicio.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"    Hasta: {fecha_limite_fin.strftime('%Y-%m-%d %H:%M:%S UTC')}")

    for pais, url in FUENTES_XML.items():
        ext = ".xml.gz" if url.endswith('.gz') else ".xml"
        archivo_temp = f"temp_{pais}{ext}"
        print(f"--> Descargando fuente de {pais}...")

        try:
            tree = obtener_arbol_xml(url, archivo_temp)
            root = tree.getroot()

            # A. Canales
            for channel in root.findall('channel'):
                id_orig = channel.get('id')
                if id_orig in canal_a_cat:
                    # Recorremos todas las categorías donde debe aparecer el canal
                    for id_nuevo, cat_nombre in canal_a_cat[id_orig]:
                        if id_nuevo not in canales_agregados[cat_nombre]:
                            ch_copy = copy.deepcopy(channel)
                            ch_copy.set('id', id_nuevo)
                            display_name = ch_copy.find('display-name')
                            if display_name is not None:
                                display_name.text = id_nuevo

                            arboles_categorias[cat_nombre].append(ch_copy)
                            canales_agregados[cat_nombre].add(id_nuevo)

            # B. Programas
            for programme in root.findall('programme'):
                canal_orig = programme.get('channel')
                start_time = programme.get('start')

                if canal_orig in canal_a_cat and start_time:
                    if es_programa_valido(start_time, fecha_limite_inicio, fecha_limite_fin):
                        # Insertamos el programa en cada una de las categorías correspondientes
                        for id_nuevo, cat_nombre in canal_a_cat[canal_orig]:
                            prog_copy = copy.deepcopy(programme)
                            prog_copy.set('channel', id_nuevo)

                            tags_a_borrar = ETIQUETAS_LIMPIEZA.get(cat_nombre, LIMPIEZA_DEFECTO)
                            if tags_a_borrar:
                                limpiar_programa(prog_copy, tags_a_borrar)

                            arboles_categorias[cat_nombre].append(prog_copy)

            print(f"    ✔ Procesado {pais} con éxito.")

        except Exception as e:
            print(f"    ❌ Error procesando {pais}: {e}")
        finally:
            if os.path.exists(archivo_temp):
                os.remove(archivo_temp)

    print("\n--> Guardando archivos EPG limpios por categoría:")
    for cat_nombre, root_cat in arboles_categorias.items():
        nombre_archivo = f"epg_{cat_nombre}.xml"
        tree_cat = ET.ElementTree(root_cat)
        ET.indent(tree_cat, space="  ", level=0)
        tree_cat.write(nombre_archivo, encoding="utf-8", xml_declaration=True)
        print(f"    ✔ Generado: {nombre_archivo}")

    print("\n¡Todas las guías optimizadas han sido creadas con éxito!")

if __name__ == "__main__":
    generar_epgs_por_categoria()
