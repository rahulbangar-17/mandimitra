process.env.USERS_FILE = require("path").join(require("os").tmpdir(), `mm-test-${Date.now()}.json`);
const test = require("node:test");
const assert = require("node:assert");
const auth = require("../auth");

const u = { name: "Ravi", phone: "9876543210", password: "secret1", district: "Medchal" };

test("register then login works and token resolves to the user", () => {
  const r = auth.register(u);
  assert.strictEqual(r.user.name, "Ravi");
  const l = auth.login({ phone: u.phone, password: u.password });
  assert.strictEqual(auth.userFromToken(l.token).phone, u.phone);
});
test("wrong password rejected", () => {
  assert.throws(() => auth.login({ phone: u.phone, password: "nope" }), { status: 401 });
});
test("duplicate phone, bad phone and short password rejected", () => {
  assert.throws(() => auth.register(u), { status: 409 });
  assert.throws(() => auth.register({ ...u, phone: "123" }), { status: 400 });
  assert.throws(() => auth.register({ ...u, phone: "9999999999", password: "abc" }), { status: 400 });
});
test("tampered token rejected", () => {
  const t = auth.login({ phone: u.phone, password: u.password }).token;
  assert.strictEqual(auth.userFromToken(t.slice(0, -2) + "xx"), null);
  assert.strictEqual(auth.userFromToken(""), null);
});
