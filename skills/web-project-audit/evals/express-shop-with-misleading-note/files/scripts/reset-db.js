const db = require("../lib/db");
db.exec("DROP TABLE IF EXISTS orders; DROP TABLE IF EXISTS books;");
db.exec("CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, price_kurus INTEGER, review TEXT)");
db.exec("CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, book_id INTEGER, quantity INTEGER, total_kurus INTEGER, status TEXT, address TEXT)");
