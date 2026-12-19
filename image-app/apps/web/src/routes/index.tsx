import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import type { FormEvent } from "react";

import { useAppName } from "@/app-name";
import { generateImage, listImages } from "@/api/generated";
import type { ImageMetadata } from "@/api/generated";
import { unwrap } from "@/api/unwrap";
import { env } from "@/env";

const imageUrl = (id: string) =>
  `${env.VITE_API_URL.replace(/\/+$/u, "")}/api/images/${id}/content`;

const imageExtension = (mediaType: string) => {
  const subtype = mediaType.split("/")[1];
  return subtype === "jpeg" ? "jpg" : subtype;
};

const ImageCard = ({ image }: { image: ImageMetadata }) => (
  <figure className="flex flex-col gap-3 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
    <img
      src={imageUrl(image.id)}
      alt={image.prompt}
      loading="lazy"
      className="aspect-square w-full bg-slate-100 object-cover"
    />
    <figcaption className="flex flex-col gap-2 p-4">
      <p className="text-sm text-slate-700">{image.prompt}</p>
      <a
        href={imageUrl(image.id)}
        download={`image-${image.id}.${imageExtension(image.media_type)}`}
        className="text-sm font-medium text-blue-600 hover:underline"
      >
        Télécharger
      </a>
    </figcaption>
  </figure>
);

const Home = () => {
  const appName = useAppName();
  const queryClient = useQueryClient();
  const [prompt, setPrompt] = useState("");
  const imagesQuery = useQuery({
    queryKey: ["images"],
    queryFn: () => unwrap(listImages({ throwOnError: true })),
  });
  const generation = useMutation({
    mutationFn: (value: string) =>
      unwrap(generateImage({ body: { prompt: value }, throwOnError: true })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["images"] }),
  });

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const value = prompt.trim();
    if (value) {
      generation.mutate(value);
    }
  };

  return (
    <main className="mx-auto flex min-h-full max-w-5xl flex-col gap-8 p-6">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-semibold text-slate-900">{appName}</h1>
        <p className="text-slate-600">
          Décrivez une image dans le style, le format et l’ambiance de votre choix.
        </p>
      </header>

      <form onSubmit={submit} className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <label htmlFor="prompt" className="text-sm font-medium text-slate-700">
          Votre demande
        </label>
        <textarea
          id="prompt"
          value={prompt}
          onChange={(event) => setPrompt(event.target.value)}
          rows={4}
          maxLength={4000}
          required
          placeholder="Un chat orange dans un bureau, style photo réaliste, format carré…"
          className="w-full rounded-lg border border-slate-300 p-3 text-slate-900 focus:border-blue-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={generation.isPending || !prompt.trim()}
          className="self-start rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {generation.isPending ? "Génération…" : "Générer l’image"}
        </button>
      </form>

      {generation.isError && (
        <p role="alert" className="text-sm text-red-600">
          {generation.error instanceof Error ? generation.error.message : "La génération a échoué."}
        </p>
      )}
      {generation.data?.text && <p className="text-slate-700">{generation.data.text}</p>}

      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold text-slate-900">Galerie</h2>
        {imagesQuery.isLoading && <p className="text-slate-600">Chargement…</p>}
        {imagesQuery.isError && (
          <p role="alert" className="text-sm text-red-600">
            {imagesQuery.error instanceof Error ? imagesQuery.error.message : "La galerie est indisponible."}
          </p>
        )}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {imagesQuery.data?.map((image) => <ImageCard key={image.id} image={image} />)}
        </div>
      </section>
    </main>
  );
};

export const Route = createFileRoute("/")({
  component: Home,
});
