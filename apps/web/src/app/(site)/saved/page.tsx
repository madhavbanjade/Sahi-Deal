import type { Metadata } from "next";
import { Suspense } from "react";

import { SavedList } from "@/components/saved/saved-list";
import { SignedOut } from "@/components/saved/signed-out";
import { ApiError, unwrap } from "@/lib/api";
import { authedApi } from "@/lib/api/server";

import Loading from "./loading";

export const metadata: Metadata = { title: "Saved offers" };

export default function SavedPage() {
  return (
    <Suspense fallback={<Loading />}>
      <Saved />
    </Suspense>
  );
}

async function Saved() {
  let items;
  try {
    items = await unwrap((await authedApi()).GET("/me/saved"));
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) items = null;
    else throw error;
  }
  return items ? <SavedList items={items} /> : <SignedOut />;
}
