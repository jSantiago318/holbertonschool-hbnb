"""Entry point for running the HBnB Flask application."""

import os

from app import create_app

app = create_app()

if __name__ == '__main__':
    # Defaults to 5000, so `python run.py` behaves as before. The part 4
    # client and the CORS list both expect 5000.
    app.run(debug=True, port=int(os.getenv('PORT', '5000')))
