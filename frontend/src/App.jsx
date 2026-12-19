
import { useState } from "react";
import { uploadCookingVideo, getMediaUrl } from "./services/api";
import "./index.css";

function translateQuantity(quantity) {
  if (!quantity) return null;

  const value = String(quantity).trim().toLowerCase();

  const translations = {
    "thoda sa": "A little",
    "thoda": "A little",
    "konchem": "A little",
    "bahut thoda": "A very small amount",
    "swad anusar": "To taste",
    "swaad anusar": "To taste",
    "zarurat ke anusar": "As needed"
  };

  return translations[value] || quantity;
}

function getIngredientQuantity(ingredient) {
  if (ingredient.normalized_quantity) {
    return ingredient.normalized_quantity;
  }

  if (ingredient.quantity_as_spoken) {
    return translateQuantity(ingredient.quantity_as_spoken);
  }

  return null;
}

function findRelevantFrame(step, frames) {
  if (!Array.isArray(frames) || frames.length === 0) {
    return null;
  }

  const timestamp = Number(step.timestamp_seconds);

  if (!Number.isFinite(timestamp) || timestamp < 0) {
    return null;
  }

  let closestFrame = null;
  let smallestGap = Infinity;

  for (const frame of frames) {
    const frameTime = Number(frame.timestamp_seconds);

    if (!Number.isFinite(frameTime) || !frame.image_url) {
      continue;
    }

    const gap = Math.abs(frameTime - timestamp);

    if (gap < smallestGap) {
      smallestGap = gap;
      closestFrame = frame;
    }
  }

  return closestFrame
    ? { frame: closestFrame, distance: smallestGap }
    : null;
}

function findFrameObservation(frame, observations) {
  if (!frame || !Array.isArray(observations)) {
    return null;
  }

  return observations.find(observation => {
    const observationTime = Number(observation.timestamp_seconds);

    return (
      observation.is_relevant === true &&
      Number.isFinite(observationTime) &&
      Math.abs(
        observationTime - Number(frame.timestamp_seconds)
      ) <= 0.5 &&
      typeof observation.observation === "string" &&
      observation.observation.trim()
    );
  }) || null;
}

function formatTimestamp(seconds) {
  const value = Number(seconds);

  if (!Number.isFinite(value) || value < 0) {
    return null;
  }

  const minutes = Math.floor(value / 60);
  const remainingSeconds = Math.floor(value % 60);

  return `${String(minutes).padStart(2, "0")}:${String(
    remainingSeconds
  ).padStart(2, "0")}`;
}

function getUnclearInformation(items) {
  if (!Array.isArray(items)) return [];

  return items
    .map(item =>
      typeof item === "string"
        ? item
        : item?.description || ""
    )
    .filter(Boolean)
    .filter(item => !/quantity for .+ not clearly mentioned/i.test(item))
    .filter(item => !/quantity.*not (specified|mentioned|clear)/i.test(item));
}

const resultStyles = {
  title: {
    fontSize: "46px",
    lineHeight: 1.3,
    fontWeight: 700,
    color: "#87371f",
    margin: "18px 0"
  },
  sectionTitle: {
    fontSize: "30px",
    lineHeight: 1.4,
    fontWeight: 700,
    color: "#87371f",
    marginBottom: "22px"
  },
  ingredientName: {
    fontSize: "22px",
    fontWeight: 700,
    color: "#302018"
  },
  ingredientAmount: {
    fontSize: "21px",
    fontWeight: 700,
    color: "#87371f",
    textAlign: "right"
  },
  instruction: {
    fontSize: "25px",
    fontWeight: 700,
    lineHeight: 1.7,
    color: "#302018",
    margin: 0,
    flex: 1
  },
  timestamp: {
    fontSize: "17px",
    fontWeight: 700,
    color: "#87371f",
    background: "#f8e8da",
    padding: "9px 15px",
    borderRadius: "25px"
  },
  observation: {
    fontSize: "20px",
    lineHeight: 1.9,
    color: "#49372d",
    marginTop: "17px"
  },
  note: {
    fontSize: "18px",
    lineHeight: 1.9,
    color: "#604b3e"
  }
};

function App() {
  const [video, setVideo] = useState(null);
  const [recipeName, setRecipeName] = useState("");
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleVideoChange(event) {
    const selectedVideo = event.target.files?.[0];

    if (!selectedVideo) return;

    if (!selectedVideo.type.startsWith("video/")) {
      setError("Please select a valid video file.");
      return;
    }

    if (preview) URL.revokeObjectURL(preview);

    setVideo(selectedVideo);
    setPreview(URL.createObjectURL(selectedVideo));
    setResult(null);
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (!video) {
      setError("Please upload a cooking video first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const data = await uploadCookingVideo(
        video,
        recipeName.trim() || "Family Recipe"
      );

      setResult(data);
    } catch (err) {
      setError(err.message || "Recipe generation failed.");
    } finally {
      setLoading(false);
    }
  }

  function resetForm() {
    if (preview) URL.revokeObjectURL(preview);

    setVideo(null);
    setPreview("");
    setRecipeName("");
    setResult(null);
    setError("");
  }

  const recipe = result?.recipe;
  const frames = result?.frames || [];
  const observations = result?.visual_observations || [];
  const ingredients = recipe?.ingredients || [];
  const cookingSteps = recipe?.cooking_steps || [];

  const unclearInformation = getUnclearInformation(
    recipe?.unclear_information
  );

  const missingQuantities = ingredients.filter(
    ingredient => !getIngredientQuantity(ingredient)
  );

  return (
    <div className="app">
      <header className="navbar">
        <a className="brand" href="/">
          <span className="brand-icon">✦</span>
          Andaaz Se AI
        </a>
        <span className="nav-label">Preserving family recipes</span>
      </header>

      <main className="container">
        <section className="hero">
          <span className="eyebrow">
            FAMILY RECIPES, PRESERVED WITH AI
          </span>

          <h1>
            Every recipe has a story.
            <br />
            <span>Let's preserve yours.</span>
          </h1>

          <p>
            Turn your grandmother's cooking videos and conversations
            into simple, beginner-friendly recipes.
          </p>
        </section>

        <section className="upload-card">
          <div className="section-heading">
            <span className="step-number">01</span>
            <div>
              <h2>Upload a cooking video</h2>
              <p>
                Choose a video with cooking instructions and commentary.
              </p>
            </div>
          </div>

          <form onSubmit={handleSubmit}>
            <label className="field-label" htmlFor="recipeName">
              Recipe name
            </label>

            <input
              id="recipeName"
              type="text"
              placeholder="e.g. Dadi's Gajar Ka Halwa"
              value={recipeName}
              onChange={event => setRecipeName(event.target.value)}
            />

            <label className="field-label">Cooking video</label>

            <label className="upload-area">
              <input
                type="file"
                accept="video/*"
                onChange={handleVideoChange}
              />

              <span className="upload-icon">↑</span>

              <strong>
                {video ? video.name : "Choose your cooking video"}
              </strong>

              <span>
                {video
                  ? `${(video.size / (1024 * 1024)).toFixed(2)} MB`
                  : "Select a video from your device"}
              </span>
            </label>

            {preview && (
              <video
                className="video-preview"
                src={preview}
                controls
              />
            )}

            {error && <p className="error-message">{error}</p>}

            <button
              className="primary-button"
              disabled={loading || !video}
            >
              {loading
                ? "Preparing your family recipe..."
                : "Generate my recipe →"}
            </button>
          </form>
        </section>

        {loading && (
          <div className="loading-card">
            <div className="loader" />
            <h3>Understanding your family recipe...</h3>
            <p>
              Transcribing speech and matching it with cooking actions.
              This may take a few minutes.
            </p>
          </div>
        )}

        {result && (
          <section className="results">
            <div className="results-heading">
              <span className="step-number">02</span>
              <div>
                <h2>Your family recipe</h2>
                <p>
                  Review the instructions, quantities and video evidence
                  extracted from your recording.
                </p>
              </div>
            </div>

            <div className="recipe-card">
              <span className="eyebrow">YOUR PRESERVED RECIPE</span>

              <h2
                className="recipe-title"
                style={resultStyles.title}
              >
                {recipe?.recipe_title || recipeName || "Family Recipe"}
              </h2>

              <div className="stats">
                <span>{ingredients.length} ingredients</span>
                <span>{cookingSteps.length} cooking steps</span>
              </div>

              <div className="result-section">
                <h3 style={resultStyles.sectionTitle}>
                  Ingredients
                </h3>

                {ingredients.length > 0 ? (
                  <ul className="ingredient-list">
                    {ingredients.map((ingredient, index) => {
                      const quantity = getIngredientQuantity(ingredient);

                      return (
                        <li key={index}>
                          <span
                            className="ingredient-name"
                            style={resultStyles.ingredientName}
                          >
                            {ingredient.name}
                          </span>

                          <span
                            className={
                              quantity
                                ? "ingredient-amount"
                                : "ingredient-missing"
                            }
                            style={resultStyles.ingredientAmount}
                          >
                            {quantity || "Not mentioned"}
                          </span>
                        </li>
                      );
                    })}
                  </ul>
                ) : (
                  <p className="muted">No ingredients were identified.</p>
                )}

                {missingQuantities.length > 0 && (
                  <p
                    className="ingredient-note"
                    style={resultStyles.note}
                  >
                    Exact quantities were not mentioned for{" "}
                    {missingQuantities.length} ingredient
                    {missingQuantities.length > 1 ? "s" : ""}.
                    Please refer to the original recording.
                  </p>
                )}
              </div>

              <div className="result-section">
                <h3 style={resultStyles.sectionTitle}>
                  Cooking instructions
                </h3>

                {cookingSteps.length > 0 ? (
                  <div className="cooking-steps-list">
                    {cookingSteps.map((step, index) => {
                      const match = findRelevantFrame(step, frames);

                      const observation = match
                        ? findFrameObservation(match.frame, observations)
                        : null;

                      const stepNumber = step.step_number || index + 1;

                      const timestamp = formatTimestamp(
                        step.timestamp_seconds
                      );

                      return (
                        <article className="cooking-step" key={index}>
                          <div className="step-content">
                            <div className="step-heading">
                              <span className="step-circle">
                                {String(stepNumber).padStart(2, "0")}
                              </span>

                              <h4 style={resultStyles.instruction}>
                                {step.instruction ||
                                  `Cooking step ${stepNumber}`}
                              </h4>

                              {timestamp && (
                                <span
                                  className="speech-timestamp"
                                  style={resultStyles.timestamp}
                                >
                                  ◷ {timestamp}
                                </span>
                              )}
                            </div>

                            {match ? (
                              <div className="visual-evidence-card">
                                <img
                                  className="step-frame"
                                  src={getMediaUrl(match.frame.image_url)}
                                  alt={`Video evidence for cooking step ${stepNumber}`}
                                  loading="lazy"
                                />

                                <div className="frame-caption">
                                  Video frame
                                  {match.distance > 1.5 &&
                                    " · Approximate reference"}
                                </div>

                                {observation && (
                                  <p
                                    className="visual-observation"
                                    style={resultStyles.observation}
                                  >
                                    <strong>What is visible:</strong>{" "}
                                    {observation.observation}
                                  </p>
                                )}
                              </div>
                            ) : (
                              <p
                                className="no-frame-message"
                                style={resultStyles.note}
                              >
                                No matching video frame is available for
                                this step.
                              </p>
                            )}
                          </div>
                        </article>
                      );
                    })}
                  </div>
                ) : (
                  <p className="muted">No cooking steps were generated.</p>
                )}

                <p
                  className="general-verification-note"
                  style={resultStyles.note}
                >
                  <strong>Note:</strong> Video frames are approximate
                  references based on timestamps. Review the original
                  recording to verify the cooking actions and sensory cues.
                </p>
              </div>

              {(unclearInformation.length > 0 ||
                missingQuantities.length > 0) && (
                <div className="result-section uncertainty">
                  <h3 style={resultStyles.sectionTitle}>
                    Details to verify
                  </h3>

                  {unclearInformation.length > 0 && (
                    <ul>
                      {unclearInformation.map((item, index) => (
                        <li key={index} style={resultStyles.note}>
                          {item}
                        </li>
                      ))}
                    </ul>
                  )}

                  {missingQuantities.length > 0 && (
                    <p style={resultStyles.note}>
                      Some ingredient quantities were not stated clearly
                      in the recording. No exact values have been assumed.
                    </p>
                  )}
                </div>
              )}
            </div>

            <button className="secondary-button" onClick={resetForm}>
              Process another video
            </button>
          </section>
        )}
      </main>

      <footer>
        <strong>Andaaz Se AI</strong>
        <p>Preserving traditions. One recipe at a time.</p>
      </footer>
    </div>
  );
}

export default App;
