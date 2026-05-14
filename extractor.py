import os
import time
from config import logger, SOURCE_FILES, DATA_DIR

class Extractor:
    """Třída pro extrakci surových (raw) dat do staging tabulek v DuckDB."""
    
    def __init__(self, con):
        self.con = con

    def extract_sources(self) -> bool:
        """Načte komprimované soubory do dočasných tabulek v paměti."""
        logger.info("--- ZAHÁJENÍ FÁZE EXTRAKCE (E) ---")
        start_time = time.time()

        for table_name, file_name in SOURCE_FILES.items():
            file_path = os.path.join(DATA_DIR, file_name)
            
            # Bezpečnostní Data Quality kontrola: Existuje soubor?
            if not os.path.exists(file_path):
                logger.error(f"Kritická chyba: Zdrojový soubor nenalezen: {file_path}")
                return False
            
            logger.info(f"Extrahuji data ze souboru {file_name} do tabulky {table_name}...")
            try:
                # Načtení dat. Použití nullstr='\\N' z dokumentace IMDb
                self.con.execute(f"""
                    CREATE TABLE {table_name} AS 
                    SELECT * FROM read_csv('{file_path}', 
                                            sep='\t', 
                                            nullstr='\\N', 
                                            header=True, 
                                            auto_detect=True);
                """)
                
                # Zjištění počtu načtených řádků
                count = self.con.sql(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
                logger.debug(f"  -> Úspěšně načteno {count:,} záznamů do {table_name}.")
                
            except Exception as e:
                logger.error(f"Chyba při parsování souboru {file_name}: {e}")
                return False

        logger.info(f"Extrakce dokončena za {time.time() - start_time:.2f} sekund.")
        return True