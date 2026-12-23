import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App";

describe("App", () => {
  it("muestra el aviso cuando falta client_secret.json y carga pilares", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/api/auth/status")) {
          return new Response(
            JSON.stringify({
              configured: false,
              authenticated: false,
              client_secret_path: "/backend/client_secret.json",
              channel: null,
              profiles: [],
              recommended_creators: [],
              category_packs: [],
              age_groups: [{ id: "13-15", label: "Adolescente (13–15 años)" }],
            })
          );
        }
        if (url.includes("/api/pillars")) {
          return new Response(
            JSON.stringify([
              { id: 1, name: "Ciencia y Curiosidad", query: "fisica", description: "" },
            ])
          );
        }
        return new Response(JSON.stringify([]));
      })
    );

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Falta configurar Google OAuth/i)).toBeInTheDocument();
    });
    expect(screen.getByText("YouTube Curator")).toBeInTheDocument();
  });

  it("muestra nombre y edad calculada cuando hay perfil autenticado", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/api/auth/status")) {
          return new Response(
            JSON.stringify({
              configured: true,
              authenticated: true,
              client_secret_path: "/backend/client_secret.json",
              channel: {
                id: "UC_1",
                title: "Perfil TV",
                display_name: "Lucas",
                effective_name: "Lucas",
                birth_date: "2012-06-15",
                age_years: 14,
                age_group: "13-15",
                is_active: 1,
              },
              profiles: [
                {
                  id: "UC_1",
                  title: "Perfil TV",
                  display_name: "Lucas",
                  effective_name: "Lucas",
                  birth_date: "2012-06-15",
                  age_years: 14,
                  age_group: "13-15",
                  is_active: 1,
                },
              ],
              recommended_creators: ["QuantumFracture", "Jaime Altozano"],
              category_packs: [
                { name: "Deporte y Mentalidad", icon: "⚽", queries: ["analisis tactico futbol"] },
              ],
              age_groups: [
                { id: "6-9", label: "Infantil (6–9 años)" },
                { id: "13-15", label: "Adolescente (13–15 años)" },
              ],
            })
          );
        }
        if (url.includes("/api/audit")) {
          return new Response(
            JSON.stringify({
              profile: { id: "UC_1", title: "Perfil TV", age_group: "13-15", is_active: 1 },
              summary: {
                subscriptions: { total: 0, growth: 0, neutral: 0, toxic: 0 },
                liked_videos: { total: 0, growth: 0, neutral: 0, toxic: 0 },
              },
              subscriptions: [],
              liked_videos: [],
            })
          );
        }
        return new Response(JSON.stringify([]));
      })
    );

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Lucas")).toBeInTheDocument();
    });
    expect(screen.getByText(/14 años/)).toBeInTheDocument();
    expect(screen.getByText(/Editar perfil/i)).toBeInTheDocument();
  });
});
