import { useAuthModal } from "../context/AuthModalContext";
import { getAccessToken } from "../utils/authSession";

interface ApiFetchOptions {
  promptOnAuthFailure?: boolean;
  redirectTo?: string;
}

export function useApi() {
  const { showLogin } = useAuthModal();

  const apiFetch = async (input: RequestInfo, init?: RequestInit, options?: ApiFetchOptions) => {
    const response = await fetch(input, init);
    if (options?.promptOnAuthFailure && [401, 403].includes(response.status) && !getAccessToken()) {
      showLogin(options.redirectTo);
    }
    return response;
  };

  return { apiFetch };
}
