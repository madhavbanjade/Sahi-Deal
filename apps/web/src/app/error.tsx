"use client"; // Error boundaries must be Client Components.

// Catches errors thrown in the route-group layouts, which (site)/error.tsx cannot.
export { default } from "./(site)/error";
