import duckdb
from config import logger

# =====================================================================
# Uživatelské funkce v Pythonu (UDF - User Defined Functions)
# =====================================================================
def clean_actor_name_udf(name: str) -> str:
    """Odstraní přebytečné mezery, převede na Title Case"""
    if not name or name == '\\N':
        return "Unknown Actor"
    return str(name).strip().title()

def determine_movie_era_udf(year: int) -> str:
    """Kategorizuje film do filmové éry (pro analytické účely)."""
    if year is None:
        return "Unknown Era"
    if year < 1980:
        return "Classic Era"
    elif year <= 2005:
        return "VHS/DVD Era"
    else:
        return "Modern Streaming Era"

class DatabaseManager:
    """Třída pro řízení životního cyklu připojení k DuckDB."""
    
    def __init__(self, in_memory: bool = True):
        self.db_path = ':memory:' if in_memory else 'imdb_relational.duckdb'
        self.con = None

    def connect(self) -> duckdb.DuckDBPyConnection:
        """Naváže připojení a nastaví optimalizační parametry."""
        logger.info(f"Navazuji připojení k databázi: {self.db_path}")
        self.con = duckdb.connect(self.db_path)
        
        # Omezení počtu vláken (Pragma příkazy pro optimalizaci paměti)
        self.con.execute("PRAGMA threads=4;")
        self.con.execute("PRAGMA memory_limit='4GB';")
        
        self._register_udfs()
        return self.con

    def _register_udfs(self) -> None:
        """Registrace Python UDF do SQL enginu DuckDB."""
        logger.info("Registruji vlastní Python UDF funkce (clean_actor_name_udf, determine_movie_era_udf)...")
        self.con.create_function('clean_actor_name_udf', clean_actor_name_udf, [str], str)
        self.con.create_function('determine_movie_era_udf', determine_movie_era_udf, [int], str)

    def close(self) -> None:
        """Uzavření databázového spojení."""
        if self.con:
            logger.info("Uzavírám připojení k databázi.")
            self.con.close()