
const textInput = document.getElementById("textInput");
const charCount = document.getElementById("charCount");
const clearBtn = document.getElementById("clearBtn");

const voiceSelect = document.getElementById("voiceSelect");
const speedRange = document.getElementById("speedRange");
const speedValue = document.getElementById("speedValue");

const generateBtn = document.getElementById("generateBtn");
const buttonText = document.getElementById("buttonText");
const statusMessage = document.getElementById("statusMessage");

const audioSection = document.getElementById("audioSection");
const audioPlayer = document.getElementById("audioPlayer");
const downloadBtn = document.getElementById("downloadBtn");

const historyList = document.getElementById("historyList");
const refreshHistory = document.getElementById("refreshHistory");


function updateCounter() {
    charCount.textContent =
        `${textInput.value.length} / 5000 characters`;
}

textInput.addEventListener("input", updateCounter);


clearBtn.addEventListener("click", () => {
    textInput.value = "";
    updateCounter();
    statusMessage.textContent = "";
    audioSection.classList.add("hidden");
    audioPlayer.pause();
});


speedRange.addEventListener("input", () => {
    const speed = Number(speedRange.value);

    if (speed === 0) {
        speedValue.textContent = "Normal";
    } else if (speed < 0) {
        speedValue.textContent = `${Math.abs(speed)}% slower`;
    } else {
        speedValue.textContent = `${speed}% faster`;
    }
});


generateBtn.addEventListener("click", async () => {

    const text = textInput.value.trim();

    if (!text) {
        statusMessage.textContent = "Please enter some text first.";
        statusMessage.style.color = "#d33";
        return;
    }

    generateBtn.disabled = true;
    buttonText.textContent = "Generating audio...";
    statusMessage.textContent = "Please wait while Vocalis creates your speech.";
    statusMessage.style.color = "#7053d8";

    audioSection.classList.add("hidden");

    try {

        const response = await fetch("/generate", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                text: text,
                voice: voiceSelect.value,
                rate: Number(speedRange.value)
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Something went wrong.");
        }

        audioPlayer.src = result.audio_url;
        downloadBtn.href = result.download_url;

        audioSection.classList.remove("hidden");

        statusMessage.textContent = result.message;
        statusMessage.style.color = "#21956a";

        loadHistory();

    } catch (error) {

        statusMessage.textContent = error.message;
        statusMessage.style.color = "#d33";

    } finally {

        generateBtn.disabled = false;
        buttonText.textContent = "Generate Speech →";

    }

});


async function loadHistory() {

    try {

        const response = await fetch("/history");

        if (!response.ok) {
            throw new Error("Could not load history.");
        }

        const history = await response.json();

        historyList.replaceChildren();

        if (history.length === 0) {
            historyList.textContent = "No conversions yet.";
            historyList.className = "empty-message";
            return;
        }

        historyList.className = "";

        history.forEach(item => {

            const card = document.createElement("div");
            card.className = "history-item";

            const text = document.createElement("p");
            text.className = "history-text";
            text.textContent = item.text.length > 100
                ? item.text.substring(0, 100) + "..."
                : item.text;

            const meta = document.createElement("p");
            meta.className = "history-meta";
            meta.textContent =
                `${item.voice} | Speed: ${item.rate}% | ${item.created_at}`;

            const actions = document.createElement("div");
            actions.className = "history-actions";

            const play = document.createElement("a");
            play.href = item.audio_url;
            play.textContent = "Play audio";
            play.target = "_blank";
            play.rel = "noopener";

            const remove = document.createElement("button");
            remove.textContent = "Delete";

            remove.addEventListener("click", async () => {

                if (!confirm("Delete this conversion?")) return;

                try {
                    const response = await fetch(
                        `/history/delete/${item.id}`,
                        { method: "DELETE" }
                    );

                    if (!response.ok) {
                        throw new Error("Unable to delete history.");
                    }

                    loadHistory();

                } catch (error) {
                    alert(error.message);
                }

            });

            actions.append(play, remove);
            card.append(text, meta, actions);
            historyList.appendChild(card);

        });

    } catch (error) {
        historyList.textContent = error.message;
    }

}


refreshHistory.addEventListener("click", loadHistory);

loadHistory();
updateCounter();
