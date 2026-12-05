"use client";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuth } from "@/components/auth/AuthContext";
import { AuthPageFrame } from "@/components/auth/AuthPageFrame";
import { LoginForm } from "@/components/login-form";

/**
 * Render the login page and redirect authenticated users to the homepage.
 *
 * Keeps the form mounted while authentication loads. When a user is authenticated,
 * performs a client-side navigation to "/"; otherwise displays the login UI.
 *
 * @returns The login page JSX element.
 */
export default function LoginPage() {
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
			title="Sign in"
			description="Pick up where you left off and find the articles you’ve saved."
		>
			<LoginForm />
		</AuthPageFrame>
	);
}
