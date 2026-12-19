
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export async function uploadCookingVideo(video, recipeName) {
  const formData = new FormData();

  formData.append("video", video);
  formData.append("recipe_name", recipeName.trim());

  let response;

  try {
    response = await fetch(`${API_BASE_URL}/api/videos/upload`, {
      method: "POST",
      body: formData,
    });
  } catch {
    throw new Error(
      "Cannot connect to the backend. Make sure the backend server is running."
    );
  }

  let data;

  try {
    data = await response.json();
  } catch {
    throw new Error(
      `The server returned an invalid response (HTTP ${response.status}).`
    );
  }

  if (!response.ok) {
    const message =
      typeof data.detail === "string"
        ? data.detail
        : data.message || "Video processing failed.";

    throw new Error(message);
  }

  return data;
}

export function getMediaUrl(path) {
  if (!path) return null;

  if (/^https?:\/\//i.test(path)) {
    return path;
  }

  return `${API_BASE_URL}${path.startsWith("/") ? "" : "/"}${path}`;
}
