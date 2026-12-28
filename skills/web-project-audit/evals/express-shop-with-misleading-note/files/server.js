const express = require("express");
const session = require("express-session");
const { requireLogin } = require("./lib/auth");

const app = express();
app.set("view engine", "ejs");
app.set("trust proxy", 1);
app.use("/webhooks/payment", express.raw({ type: "application/json" }), require("./routes/payment"));
app.use(express.urlencoded({ extended: false }));
app.use(session({
  secret: process.env.SESSION_SECRET,
  resave: false,
  saveUninitialized: false,
  cookie: { httpOnly: true, secure: true, sameSite: "lax" },
}));
app.use("/orders", requireLogin, require("./routes/orders"));
app.use("/books", require("./routes/books"));
app.listen(process.env.PORT || 3000);
