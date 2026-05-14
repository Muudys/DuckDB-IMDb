import time
import os
from config import logger, EXPORT_DIR

class Analyzer:
    """Třída pro analytické dotazy a extrakci do CSV souborů."""
    
    def __init__(self, con):
        self.con = con

    def run_all_analytics(self) -> None:
        """Spustí postupně všechny analytické reporty a rovnou je uloží."""
        logger.info("--- ZAHÁJENÍ FÁZE ANALYTIKY (A) ---")
        self.analyze_top_actors()
        self.analyze_movie_eras()
        self.analyze_top_movies()

    def analyze_top_actors(self) -> None:
        """Komplexní SQL analytika (Podmíněné sčítání)."""
        logger.info("Spouštím složitou podmíněnou agregaci (TOP Herci)...")
        query = """
        SELECT 
            RANK() OVER (ORDER BY masterpiece_count DESC, total_votes DESC) AS rank,
            actor_name,
            masterpiece_count,
            average_movie_count,
            flop_count,
            total_votes
        FROM (
            SELECT 
                a.actor_id,
                a.clean_name AS actor_name,
                COUNT(CASE WHEN r.avg_rating >= 8.5 THEN 1 END) AS masterpiece_count,
                COUNT(CASE WHEN r.avg_rating >= 6.0 AND r.avg_rating < 8.5 THEN 1 END) AS average_movie_count,
                COUNT(CASE WHEN r.avg_rating < 6.0 THEN 1 END) AS flop_count,
                SUM(r.votes) AS total_votes
            FROM Z_Actor a
            JOIN Z_Movie_Actor ma ON a.actor_id = ma.actor_id
            JOIN Z_Movie m ON ma.movie_id = m.movie_id
            JOIN Z_Rating r ON m.movie_id = r.movie_id
            WHERE m.release_year >= 2000 AND r.votes > 100000
            GROUP BY a.actor_id, a.clean_name
        ) 
        WHERE masterpiece_count > 0
        ORDER BY rank
        LIMIT 100;
        """
        df_result = self.con.sql(query).df()
        print("\n=========================================================================")
        print(" 1. TOP 100 Herců 21. století podle počtu mistrovských děl (Rating >= 8.5)")
        print("=========================================================================")
        print(df_result.to_string(index=False))
        
        # Uložení výsledku analýzy do samostatného CSV
        export_path = os.path.join(EXPORT_DIR, "report_top_actors.csv")
        df_result.to_csv(export_path, sep=';', index=False, encoding='utf-8')
        logger.debug(f"  -> Výsledek analýzy uložen do reportu: {export_path}")

    def analyze_movie_eras(self) -> None:
        """Analýza agregující data s využitím napojení na tabulku ér."""
        logger.info("Spouštím agregaci podle filmových ér (JOIN na tabulku Z_Era)...")
        query = """
        SELECT 
            e.era_name as filmova_era,
            COUNT(m.movie_id) as pocet_filmu,
            ROUND(AVG(r.avg_rating), 2) as prumerne_hodnoceni,
            SUM(r.votes) as celkovy_pocet_hlasu
        FROM Z_Movie m
        JOIN Z_Rating r ON m.movie_id = r.movie_id
        JOIN Z_Era e ON m.era_id = e.era_id 
        WHERE r.votes > 10000 AND e.era_name != 'Unknown Era'
        GROUP BY e.era_name
        ORDER BY celkovy_pocet_hlasu DESC;
        """
        df_result = self.con.sql(query).df()
        print("\n=========================================================================")
        print(" 2. Analýza Filmových Ér (Demonstrace normalizace a JOINu na tabulku ér)")
        print("=========================================================================")
        print(df_result.to_string(index=False))
        
        # Uložení výsledku analýzy do samostatného CSV
        export_path = os.path.join(EXPORT_DIR, "report_movie_eras.csv")
        df_result.to_csv(export_path, sep=';', index=False, encoding='utf-8')
        logger.debug(f"  -> Výsledek analýzy uložen do reportu: {export_path}")

    def analyze_top_movies(self) -> None:
        """Pohled na nejlepší filmy."""
        logger.info("Spouštím dotaz na absolutní megahity...")
        query = """
        SELECT 
            m.title as nazev_filmu,
            m.release_year as rok_vydani,
            m.runtime_minutes as delka_minuty,
            r.avg_rating as hodnoceni,
            r.votes as pocet_hlasu
        FROM Z_Movie m
        JOIN Z_Rating r ON m.movie_id = r.movie_id
        WHERE r.votes > 1000000 
        ORDER BY r.avg_rating DESC
        LIMIT 100;
        """
        df_result = self.con.sql(query).df()
        print("\n=========================================================================")
        print(" 3. TOP 100 Nejslavnějších filmů historie (Více než 1 milion hodnocení)")
        print("=========================================================================")
        print(df_result.to_string(index=False))
        print("=========================================================================\n")
        
        # Uložení výsledku analýzy do samostatného CSV
        export_path = os.path.join(EXPORT_DIR, "report_top_movies.csv")
        df_result.to_csv(export_path, sep=';', index=False, encoding='utf-8')
        logger.debug(f"  -> Výsledek analýzy uložen do reportu: {export_path}")


    def export_database_to_csv(self) -> None:
        """Export čistých tabulek do CSV"""
        logger.info("--- ZAHÁJENÍ FÁZE EXPORTU ZÁKLADNÍCH TABULEK (L) ---")
        tables_to_export = ['Z_Era', 'Z_Movie', 'Z_Actor', 'Z_Movie_Actor', 'Z_Rating']
        
        start_time = time.time()
        for table in tables_to_export:
            file_path = os.path.join(EXPORT_DIR, f"{table.lower()}.csv")
            self.con.execute(f"COPY {table} TO '{file_path}' (HEADER, DELIMITER ';');")
            count = self.con.sql(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            logger.debug(f"  -> Vyexportována vyčištěná databázová tabulka: {file_path} ({count:,} záznamů)")
            
        logger.info(f"Export tabulek dokončen za {time.time() - start_time:.2f} s")