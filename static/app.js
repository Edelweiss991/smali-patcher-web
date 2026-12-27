const form = document.querySelector("#preview-form");
const button = document.querySelector("#preview-button");
const resultPanel = document.querySelector("#result-panel");
const resultOutput = document.querySelector("#result-output");
const statusMessage = document.querySelector("#status-message");
const copyButton = document.querySelector("#copy-button");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  statusMessage.textContent = "";
  statusMessage.classList.remove("success");
  resultPanel.hidden = true;
  button.disabled = true;

  const formData = new FormData(form);
  try {
    const response = await fetch("/api/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        config: formData.get("config"),
        key: formData.get("key"),
        value: formData.get("value"),
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Pratinjau gagal dibuat.");

    resultOutput.textContent = data.preview;
    resultPanel.hidden = false;
    statusMessage.textContent = "Pratinjau berhasil dibuat. Tidak ada file yang diubah.";
    statusMessage.classList.add("success");
  } catch (error) {
    statusMessage.textContent = error.message || "Tidak dapat terhubung ke server lokal.";
  } finally {
    button.disabled = false;
  }
});

copyButton.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(resultOutput.textContent);
    statusMessage.textContent = "Hasil disalin ke clipboard.";
    statusMessage.classList.add("success");
  } catch {
    statusMessage.textContent = "Clipboard tidak tersedia di browser ini.";
    statusMessage.classList.remove("success");
  }
});
