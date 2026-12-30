# ACNJ University Frontend

These are the existing website pages and assets. Flask serves them from the project root, so use the project instructions in `../README.md` and open `http://127.0.0.1:5502/` after starting Flask.

The course explorer loads course cards from `GET /api/courses`. The chatbot submits questions to `POST /api/chat`; answers are read from the MySQL database. Opening the HTML files directly or using Live Server will not connect to the API because the frontend expects Flask to serve both pages and API on the same local address.

The faculty profiles and campus tour remain illustrative static content because the provided database has no faculty roster or campus photo records.
