const router = require("express").Router();
const db = require("../lib/db");

const SORTS = { fiyat: "price_kurus", ad: "title" };

router.get("/", (req, res) => {
  const column = SORTS[req.query.sirala] || "title";
  const books = db.prepare(`SELECT * FROM books ORDER BY ${column}`).all();
  const q = (req.query.q || "").toLowerCase();
  res.render("books", { q: req.query.q || "", books: books.filter((b) => b.title.toLowerCase().includes(q)) });
});

module.exports = router;
