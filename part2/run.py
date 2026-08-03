"""Entry point for running the HBnB Flask application."""

import os

from app import create_app

app = create_app()

if __name__ == '__main__':
    # Defaults to 5000, so `python run.py` behaves as before. run_all.py sets
    # PORT so part 2 and part 3 can run at the same time.
    app.run(debug=True, port=int(os.getenv('PORT', '5000')))
