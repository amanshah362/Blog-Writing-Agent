from pathlib import Path
from dotenv import load_dotenv

app_dir = Path(__file__).resolve().parent
load_dotenv(app_dir / ".env")

from app.graph.build_graph import app as graph 

print(graph.get_graph().draw_mermaid())

png_path = app_dir.parent / "graph.png"
graph.get_graph().draw_mermaid_png(output_file_path=str(png_path))
print(f"Saved: {png_path}")