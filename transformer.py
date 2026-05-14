import time
from config import logger

class Transformer:
    """Třída pro čištění dat, dekompozici a plnění čistého relačního schématu (3NF)."""
    
    def __init__(self, con):
        self.con = con

    def create_target_schema(self) -> None:
        """Definice striktního relačního schématu (DDL s primárními a cizími klíči)."""
        logger.info("--- ZAHÁJENÍ FÁZE TRANSFORMACE (T) ---")
        logger.info("Vytvářím striktní znormalizované DDL pro výstupní model...")
        
        self.con.execute("""
            -- Tabulka Éry (Zamezení duplicitám textu)
            CREATE TABLE Z_Era (
                era_id INTEGER PRIMARY KEY,
                era_name VARCHAR(50) UNIQUE NOT NULL
            );
            
            -- Tabulka Filmy (Upravená o cizí klíč na Z_Era)
            CREATE TABLE Z_Movie (
                movie_id INTEGER PRIMARY KEY, -- Syntetický klíč (Sekvence)
                imdb_id VARCHAR(20) UNIQUE NOT NULL,
                title VARCHAR(1000) NOT NULL,
                release_year INTEGER,
                runtime_minutes INTEGER,
                era_id INTEGER REFERENCES Z_Era(era_id) -- Cizí klíč
            );
            
            -- Tabulka Herci
            CREATE TABLE Z_Actor (
                actor_id INTEGER PRIMARY KEY,
                imdb_name_id VARCHAR(20) UNIQUE NOT NULL,
                clean_name VARCHAR(500) NOT NULL,
                birth_year INTEGER
            );
            
            -- Vazební tabulka (M:N)
            CREATE TABLE Z_Movie_Actor (
                movie_id INTEGER REFERENCES Z_Movie(movie_id),
                actor_id INTEGER REFERENCES Z_Actor(actor_id),
                role_category VARCHAR(50),
                PRIMARY KEY (movie_id, actor_id)
            );
            
            -- Tabulka Hodnocení (1:1 k Z_Movie)
            CREATE TABLE Z_Rating (
                movie_id INTEGER PRIMARY KEY REFERENCES Z_Movie(movie_id),
                avg_rating DOUBLE,
                votes INTEGER
            );
        """)

    def transform_and_clean_data(self) -> None:
        """Vlastní čištění (Regex, UDF, Try_Cast) a plnění do výstupních tabulek."""
        start_time = time.time()
        
        # 1. Transformace Ér (Dynamické naplnění z UDF)
        logger.info("Buduji tabulku filmových ér (Z_Era) pomocí Python UDF funkce...")
        self.con.execute("""
            INSERT INTO Z_Era (era_id, era_name)
            SELECT 
                ROW_NUMBER() OVER () AS era_id,
                era_name
            FROM (
                SELECT DISTINCT determine_movie_era_udf(TRY_CAST(REGEXP_REPLACE(CAST(startYear AS VARCHAR), '[^0-9]', '', 'g') AS INTEGER)) AS era_name
                FROM raw_titles
                WHERE titleType = 'movie'
            ) WHERE era_name IS NOT NULL;
        """)

        # 2. Transformace Filmů (Regex, CTE a Lookup do  Z_Era)
        logger.info("Aplikuji REGEXP_REPLACE a napojuji filmy na tabulku ér...")
        self.con.execute("""
            INSERT INTO Z_Movie
            -- Využití CTE (WITH) pro optimalizaci výkonu
            WITH CleanedMovies AS (
                SELECT 
                    tconst,
                    primaryTitle,
                    TRY_CAST(REGEXP_REPLACE(CAST(startYear AS VARCHAR), '[^0-9]', '', 'g') AS INTEGER) as r_year,
                    TRY_CAST(REGEXP_REPLACE(CAST(runtimeMinutes AS VARCHAR), '[^0-9]', '', 'g') AS INTEGER) as r_mins
                FROM raw_titles
                WHERE titleType = 'movie' AND primaryTitle IS NOT NULL
            ),
            MoviesWithEra AS (
                SELECT 
                    tconst,
                    primaryTitle,
                    r_year,
                    r_mins,
                    -- UDF zavoláme jen jednou nad už vyčištěnými daty
                    determine_movie_era_udf(r_year) as era_name
                FROM CleanedMovies
            )
            -- Finální JOIN pro naplnění Z_Movie s odkazem na Z_Era
            SELECT 
                ROW_NUMBER() OVER () AS movie_id,
                m.tconst,
                m.primaryTitle,
                m.r_year,
                m.r_mins,
                e.era_id
            FROM MoviesWithEra m
            LEFT JOIN Z_Era e ON m.era_name = e.era_name;
        """)

        # 3. Transformace Herců (Aplikace čistící UDF funkce na text)
        logger.info("Aplikuji čistící Python UDF funkci (clean_actor_name_udf) na jména herců...")
        self.con.execute("""
            INSERT INTO Z_Actor
            SELECT 
                ROW_NUMBER() OVER () AS actor_id,
                nconst,
                clean_actor_name_udf(primaryName),
                TRY_CAST(REGEXP_REPLACE(CAST(birthYear AS VARCHAR), '[^0-9]', '', 'g') AS INTEGER)
            FROM raw_names
            WHERE primaryName IS NOT NULL;
        """)

        # 4. Transformace Vazeb (Propojení dvou odlišných IDček + OŠETŘENÍ DUPLICIT)
        logger.info("Buduji vazební entitu Z_Movie_Actor (~50M řádků) s odstraněním duplicit...")
        self.con.execute("""
            INSERT INTO Z_Movie_Actor
            SELECT 
                m.movie_id,
                a.actor_id,
                MAX(p.category) as role_category
            FROM raw_principals p
            JOIN Z_Movie m ON p.tconst = m.imdb_id
            JOIN Z_Actor a ON p.nconst = a.imdb_name_id
            WHERE p.category IN ('actor', 'actress')
            GROUP BY m.movie_id, a.actor_id;
        """)

        # 5. Transformace Hodnocení
        logger.info("Připojuji data o uživatelském hodnocení (Z_Rating)...")
        self.con.execute("""
            INSERT INTO Z_Rating
            SELECT 
                m.movie_id,
                TRY_CAST(r.averageRating AS DOUBLE),
                TRY_CAST(r.numVotes AS INTEGER)
            FROM raw_ratings r
            JOIN Z_Movie m ON r.tconst = m.imdb_id;
        """)
        
        logger.info(f"Transformace a Data Quality čištění dokončeno za {time.time() - start_time:.2f} s")