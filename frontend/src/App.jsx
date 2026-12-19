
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

  return "Not specified";
}

function getQuantitySource(ingredient) {
  if (ingredient.quantity_status === "visual") {
    return "From video";
  }

  if (
    ingredient.quantity_status === "spoken" ||
    ingredient.quantity_as_spoken
  ) {
    return "From speech";
  }

  return "Unknown";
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
    ? {
        frame: closestFrame,
        distance: smallestGap
      }
    : null;
}

function findFrameObservation(frame, observations) {
  if (!frame || !Array.isArray(observations)) {
    return null;
  }

  return observations.find(observation => {
    const observationTime = Number(
      observation.timestamp_seconds
    );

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

    if (preview) {
      URL.revokeObjectURL(preview);
    }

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
    if (preview) {
      URL.revokeObjectURL(preview);
    }

    setVideo(null);
    setPreview("");
    setRecipeName("");
    setResult(null);
    setError("");
  }

  const recipe = result?.recipe;
  const frames = result?.frames || [];
  const observations = result?.visual_observations || [];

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

            {error && (
              <p className="error-message">{error}</p>
            )}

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
            </p>
          </div>
        )}

        {result && (
          <section className="results">
            <div className="results-heading">
              <span className="step-number">02</span>

              <div>
                <h2>Your family recipe</h2>
                <p>Your video has been processed successfully.</p>
              </div>
            </div>

            <div className="recipe-card">
              <span className="eyebrow">
                YOUR PRESERVED RECIPE
              </span>

              <h2>
                {recipe?.recipe_title || recipeName || "Family Recipe"}
              </h2>

              <div className="stats">
                <span>
                  {recipe?.ingredients?.length || 0} ingredients
                </span>
                <span>
                  {recipe?.cooking_steps?.length || 0} cooking steps
                </span>
                <span>
                  {frames.length} video frames
                </span>
              </div>

              <div className="result-section">
                <h3>Ingredients</h3>

                {recipe?.ingredients?.length ? (
                  <ul className="ingredient-list">
                    {recipe.ingredients.map((ingredient, index) => (
                      <li key={index}>
                        <span>{ingredient.name}</span>

                        <div className="ingredient-quantity">
                          <strong>
                            {getIngredientQuantity(ingredient)}
                          </strong>
                          <small>
                            {getQuantitySource(ingredient)}
                          </small>
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="muted">
                    No ingredients were identified.
                  </p>
                )}
              </div>

              <div className="result-section">
                <h3>Cooking instructions</h3>

                {recipe?.cooking_steps?.length ? (
                  recipe.cooking_steps.map((step, index) => {
                    const match = findRelevantFrame(step, frames);

                    const observation = match
                      ? findFrameObservation(
                          match.frame,
                          observations
                        )
                      : null;

                    return (
                      <article
                        className="cooking-step"
                        key={index}
                      >
                        <div className="step-circle">
                          {step.step_number || index + 1}
                        </div>

                        <div className="step-content">
                          <p>{step.instruction}</p>

                          {step.timestamp_seconds != null && (
                            <span className="timestamp">
                              Speech timestamp:{" "}
                              {Number(step.timestamp_seconds).toFixed(1)}s
                            </span>
                          )}

                          {match ? (
                            <>
                              <figure className="step-frame">
                                <img
                                  src={getMediaUrl(
                                    match.frame.image_url
                                  )}
                                  alt={`Video reference for step ${
                                    step.step_number || index + 1
                                  }`}
                                  loading="lazy"
                                />

                                <figcaption>
                                  Video reference at{" "}
                                  {Number(
                                    match.frame.timestamp_seconds
                                  ).toFixed(1)}s
                                  {" · "}
                                  {match.distance <= 1.5
                                    ? "Nearby frame"
                                    : "Approximate frame"}
                                </figcaption>
                              </figure>

                              {observation && (
                                <p className="evidence">
                                  {observation.observation}
                                </p>
                              )}

                              <small className="verification-note">
                                Refer to the video to confirm the exact
                                cooking action and visual cue.
                              </small>
                            </>
                          ) : (
                            <p className="evidence">
                              No matching video frame is available
                              for this step.
                            </p>
                          )}
                        </div>
                      </article>
                    );
                  })
                ) : (
                  <p className="muted">
                    No cooking steps were generated.
                  </p>
                )}
              </div>

              {recipe?.unclear_information?.length > 0 && (
                <div className="result-section uncertainty">
                  <h3>Things to confirm</h3>

                  <ul>
                    {recipe.unclear_information.map((item, index) => (
                      <li key={index}>
                        {typeof item === "string"
                          ? item
                          : item.description || JSON.stringify(item)}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            <button
              className="secondary-button"
              onClick={resetForm}
            >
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
