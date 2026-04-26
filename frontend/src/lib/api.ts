export async function sendQuery(message: string): Promise<string> {
  const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const API_KEY = process.env.NEXT_PUBLIC_API_KEY || "demo-secure-key";

  try {
    const response = await fetch(`${API_URL}/api/v1/query`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": API_KEY,
      },
      // Note: Backend schema expects "query" instead of "message"
      body: JSON.stringify({ query: message }),
    });

    if (!response.ok) {
      if (response.status === 401) throw new Error("Unauthorized request");
      
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || "Server busy, try again");
    }

    const data = await response.json();
    return data.answer || "No response";

  } catch (error: any) {
    if (error.message.includes("Failed to fetch") || error.name === "TypeError") {
      throw new Error("Backend not reachable");
    }
    throw error;
  }
}

// Keeping generation of title to not break existing frontend
export async function generateTitle(message: string): Promise<string> {
  const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const API_KEY = process.env.NEXT_PUBLIC_API_KEY || "demo-secure-key";

  try {
    const response = await fetch(`${API_URL}/api/v1/title`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": API_KEY,
      },
      body: JSON.stringify({ query: message }),
    });

    if (!response.ok) return "New Chat";

    const data = await response.json();
    return data.answer || "New Chat";
  } catch (error) {
    return "New Chat";
  }
}
