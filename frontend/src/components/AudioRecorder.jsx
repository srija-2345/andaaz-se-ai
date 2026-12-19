
import { useRef, useState } from "react";
import { Mic, Square, Upload } from "lucide-react";
import api from "../services/api";

function AudioRecorder() {
    const [recipeName, setRecipeName] = useState("");
    const [recording, setRecording] = useState(false);
    const [audioBlob, setAudioBlob] = useState(null);
    const [status, setStatus] = useState("");
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(false);

    const mediaRecorderRef = useRef(null);
    const chunksRef = useRef([]);

    const startRecording = async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({
                audio: true
            });

            chunksRef.current = [];

            const recorder = new MediaRecorder(stream);
            mediaRecorderRef.current = recorder;

            recorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    chunksRef.current.push(event.data);
                }
            };

            recorder.onstop = () => {
                const blob = new Blob(chunksRef.current, {
                    type: recorder.mimeType
                });

                setAudioBlob(blob);
                stream.getTracks().forEach((track) => track.stop());
                setStatus("Recording completed. Ready to upload.");
            };

            recorder.start();
            setRecording(true);
            setAudioBlob(null);
            setResult(null);
            setStatus("Recording in progress...");
        } catch {
            setStatus("Microphone permission denied or unavailable.");
        }
    };

    const stopRecording = () => {
        if (mediaRecorderRef.current?.state === "recording") {
            mediaRecorderRef.current.stop();
            setRecording(false);
        }
    };

    const uploadRecording = async () => {
        if (!recipeName.trim() || !audioBlob) {
            setStatus("Enter a recipe name and record audio first.");
            return;
        }

        const formData = new FormData();
        formData.append("recipe_name", recipeName.trim());

        const audioFile = new File(
            [audioBlob],
            "recipe-recording.webm",
            { type: audioBlob.type || "audio/webm" }
        );

        formData.append("audio", audioFile);

        try {
            setLoading(true);
            setResult(null);
            setStatus("Uploading your recording...");

            const uploadResponse = await api.post(
                "/api/recipes/upload",
                formData
            );

            const fileName = uploadResponse.data.file_name;

            setStatus("Transcribing audio and generating your recipe...");

            const response = await api.post(
                `/api/recipes/transcribe/${encodeURIComponent(fileName)}`,
                null,
                {
                    params: {
                        recipe_name: recipeName.trim()
                    }
                }
            );

            setResult(response.data);
            setStatus("Processing completed!");
        } catch (error) {
            setStatus(
                error.response?.data?.detail ||
                "Something went wrong while processing your recording."
            );
        } finally {
            setLoading(false);
        }
    };

    return (
        <section className="upload-card">
            <h2>Preserve Your Family Recipes</h2>
            <p>
                Record naturally in Telugu, Hindi, English, or a mixture.
                We'll turn the narration into a structured recipe.
            </p>

            <input
                type="text"
                placeholder="Enter recipe name (e.g. Maggi)"
                value={recipeName}
                onChange={(event) => setRecipeName(event.target.value)}
            />

            <div className="recording-controls">
                <button
                    type="button"
                    onClick={startRecording}
                    disabled={recording || loading}
                >
                    <Mic size={18} />
                    Start Recording
                </button>

                <button
                    type="button"
                    onClick={stopRecording}
                    disabled={!recording}
                >
                    <Square size={18} />
                    Stop
                </button>
            </div>

            <button
                type="button"
                onClick={uploadRecording}
                disabled={recording || !audioBlob || loading}
            >
                <Upload size={18} />
                {loading ? "Processing..." : "Upload Recording"}
            </button>

            <p style={{ marginTop: "15px" }}>{status}</p>

            {result && (
                <div className="transcript-result">
                    <h3>{result.recipe?.recipe_title || recipeName}</h3>

                    <p>
                        <strong>Detected language:</strong>{" "}
                        {result.detected_language}
                    </p>

                    <h3>Original Transcript</h3>
                    <p>{result.transcript}</p>

                    {result.recipe ? (
                        <>
                            <h3>Ingredients</h3>
                            {result.recipe.ingredients?.length > 0 ? (
                                <ul>
                                    {result.recipe.ingredients.map((item, index) => (
                                        <li key={index}>
                                            <strong>{item.name}</strong>
                                            {item.quantity_as_spoken
                                                ? ` — ${item.quantity_as_spoken}`
                                                : " — Quantity not specified"}
                                        </li>
                                    ))}
                                </ul>
                            ) : (
                                <p>No ingredients were identified.</p>
                            )}

                            <h3>Cooking Steps</h3>
                            {result.recipe.cooking_steps?.map((step) => (
                                <div key={step.step_number}>
                                    <p>
                                        <strong>Step {step.step_number}:</strong>{" "}
                                        {step.instruction}
                                    </p>
                                    {step.sensory_cue && (
                                        <p>
                                            <strong>Cooking cue:</strong>{" "}
                                            {step.sensory_cue}
                                        </p>
                                    )}
                                    {step.requires_visual_verification && (
                                        <p>
                                            <strong>Needs visual verification:</strong>{" "}
                                            This detail needs video evidence.
                                        </p>
                                    )}
                                </div>
                            ))}

                            <h3>Important Cooking Cues</h3>
                            {result.recipe.important_cooking_cues?.length > 0 ? (
                                <ul>
                                    {result.recipe.important_cooking_cues.map((cue, index) => (
                                        <li key={index}>{cue}</li>
                                    ))}
                                </ul>
                            ) : (
                                <p>No additional cues were identified.</p>
                            )}

                            <h3>Unclear Information</h3>
                            {result.recipe.unclear_information?.length > 0 ? (
                                <ul>
                                    {result.recipe.unclear_information.map((item, index) => (
                                        <li key={index}>{item}</li>
                                    ))}
                                </ul>
                            ) : (
                                <p>No unclear information was reported by the agent.</p>
                            )}
                        </>
                    ) : (
                        <p>
                            Recipe generation failed:{" "}
                            {result.recipe_generation_error}
                        </p>
                    )}
                </div>
            )}
        </section>
    );
}

export default AudioRecorder;
