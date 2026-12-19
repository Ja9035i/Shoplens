// Talks to the ShopLens API. Only NEXT_PUBLIC_ variables reach the browser.
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// Same shape as the Product model in backend/api/main.py.
export type Product = {
  article_id: string;
  name: string;
  product_type: string;
  product_group: string;
  colour: string;
  department: string;
  description: string | null;
};

export async function fetchTrending(): Promise<Product[]> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/trending`);
  } catch {
    // fetch itself failed: the API is off, or the network is down.
    throw new Error("Could not reach the API");
  }
  if (!response.ok) {
    throw new Error(`The API answered with status ${response.status}`);
  }
  return response.json();
}
