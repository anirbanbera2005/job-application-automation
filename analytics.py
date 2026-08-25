import pandas as pd
import os
import time
from constants import HISTORY_CSV, ANALYTICS_DIR
from logger import sys_logger

class AnalyticsGenerator:
    """
    Compiles pipeline statistics and exports premium HTML reports[cite: 1].
    """
    
    @staticmethod
    def generate_report() -> None:
        if not os.path.exists(HISTORY_CSV):
            sys_logger.warning("No history database found to generate analytics.")
            return
            
        if not os.path.exists(ANALYTICS_DIR):
            os.makedirs(ANALYTICS_DIR)
            
        try:
            df = pd.read_csv(HISTORY_CSV)
            total_sent = len(df)
            total_replied = len(df[df['replied'] == 1])
            success_rate = round((total_replied / total_sent * 100), 2) if total_sent > 0 else 0
            
            html_content = f"""
            <html>
            <head>
                <title>Outreach Analytics</title>
                <style>
                    body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #121212; color: #e0e0e0; margin: 40px; }}
                    h1 {{ color: #ffffff; border-bottom: 1px solid #333; padding-bottom: 10px; }}
                    .stat-box {{ background-color: #1e1e1e; padding: 20px; border-radius: 8px; display: inline-block; margin-right: 20px; text-align: center; width: 150px; box-shadow: 0 4px 6px rgba(0,0,0,0.3); }}
                    .stat-value {{ font-size: 28px; font-weight: bold; color: #4caf50; }}
                    .stat-label {{ font-size: 14px; color: #aaa; margin-top: 5px; }}
                    table {{ width: 100%; border-collapse: collapse; margin-top: 30px; background-color: #1e1e1e; }}
                    th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #333; }}
                    th {{ background-color: #2c2c2c; color: #fff; }}
                </style>
            </head>
            <body>
                <h1>Pipeline Analytics Dashboard</h1>
                <p>Generated: {time.strftime("%Y-%m-%d %H:%M:%S")}</p>
                
                <div style="display: flex; margin-bottom: 30px;">
                    <div class="stat-box">
                        <div class="stat-value">{total_sent}</div>
                        <div class="stat-label">Total Emails Sent</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{total_replied}</div>
                        <div class="stat-label">Total Replies</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{success_rate}%</div>
                        <div class="stat-label">Reply Rate</div>
                    </div>
                </div>
            </body>
            </html>
            """
            
            output_file = os.path.join(ANALYTICS_DIR, "analytics_report.html")
            with open(output_file, 'w') as f:
                f.write(html_content)
                
            sys_logger.info(f"Analytics report generated: {output_file}")
            
        except Exception as e:
            sys_logger.error(f"Error generating analytics: {e}")