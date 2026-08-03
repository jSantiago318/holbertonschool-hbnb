# HBnB Evolution

A simple AirBnB clone, built in four parts.

- [part1/](part1/) - UML diagrams and technical docs.
- [part2/](part2/) - The API. Data is kept in memory.
- [part3/](part3/) - Adds logins, user roles and a real database.
- [part4/](part4/) - A web page that talks to the part 3 API.

## Run everything at once

One command starts all four parts and opens them in your browser.

On macOS and Linux:

```bash
python3 run_all.py
```

On Windows:

```powershell
py run_all.py
```

It builds the virtual environments if they are missing, installs what is
needed, adds the first admin user, starts the servers and opens four tabs.
Press Ctrl+C to stop everything.

| Tab | Address |
| --- | ------- |
| part 1 docs | <http://127.0.0.1:8001/> |
| part 2 API | <http://127.0.0.1:5001/api/v1/> |
| part 3 API | <http://127.0.0.1:5000/api/v1/> |
| part 4 site | <http://127.0.0.1:8000/index.html> |

Log in with `admin@hbnb.io` and the password `admin1234`.

Part 3 keeps port 5000 because the part 4 page expects it there. Part 2 moves
to 5001 so both can run together.

Add `--no-browser` if you want the servers without the tabs.

If a part fails to start, its output is written to `.run_all_logs/`.

Each part also has its own README if you would rather run them one at a time.
