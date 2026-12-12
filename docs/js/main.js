async function loadConversion() {
  try {
    const [schemaResponse, sqlResponse, summaryResponse] = await Promise.all([
      fetch("./data/sample-schema.json"),
      fetch("./data/generated.sql"),
      fetch("./data/conversion-summary.json"),
    ]);
    if (![schemaResponse, sqlResponse, summaryResponse].every((response) => response.ok)) {
      throw new Error("Saved conversion files are unavailable");
    }
    const [schema, sql, summary] = await Promise.all([
      schemaResponse.json(), sqlResponse.text(), summaryResponse.json(),
    ]);
    document.querySelector("#schema-output").textContent = JSON.stringify(schema, null, 2);
    document.querySelector("#sql-output").textContent = sql;
    document.querySelector("#sql-status").textContent = `${summary.sqlite_valid ? "SQLite validated" : "Validation failed"} · ${summary.validation}`;
  } catch (error) {
    document.querySelector("#schema-output").textContent = error.message;
    document.querySelector("#sql-output").textContent = "Run python -m src.demo to regenerate sample output.";
  }
}
loadConversion();
document.querySelector("#copy-sql")?.addEventListener("click", async (event) => {
  const code = document.querySelector("#sql-output").textContent;
  try {
    await navigator.clipboard.writeText(code);
    event.currentTarget.textContent = "Copied";
  } catch {
    event.currentTarget.textContent = "Select SQL to copy";
  }
});
