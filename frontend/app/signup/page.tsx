"use client";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuth } from "@/components/auth/AuthContext";
import { AuthPageFrame } from "@/components/auth/AuthPageFrame";
import { SignupForm } from "@/components/signup-form";

/**
 * Render the signup page and redirect authenticated users to the home route.
 *
 * Uses authentication context to redirect signed-in users while keeping pending form feedback visible.
 *
 * @returns The signup page JSX element.
 */
export default function SignupPage() {
	const { user, loading } = useAuth();

	const router = useRouter();

	useEffect(() => {
		if (!loading && user) {
			router.push("/");
		}
	}, [user, loading, router]);
	// Keep the form mounted while signing in so pending feedback remains visible.
	return (
		<AuthPageFrame
			title="Create an account"
			description="Save articles from the archive so you can come back to them later."
		>
			<SignupForm />
		</AuthPageFrame>
	);
}
