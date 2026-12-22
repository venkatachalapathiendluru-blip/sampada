import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "EDR GROUPS PVT LTD",
    short_name: "EDR GROUPS",
    description: "Property decisions, made clearer. Explore residential opportunities in Tirupati.",
    start_url: "/",
    display: "standalone",
    background_color: "#fbfaf7",
    theme_color: "#23473a",
    orientation: "portrait-primary",
    icons: [
      { src: "/icons/edr-app-icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/assets/branding/edr-groups-summit-logo.png", sizes: "4096x4096", type: "image/png", purpose: "maskable" },
      { src: "/assets/branding/edr-groups-summit-logo.png", sizes: "4096x4096", type: "image/png", purpose: "any" },
    ],
  };
}
