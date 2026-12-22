"""
Avvia l'applicazzione in 'development'
In produzione si usa Gunicorn.
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
