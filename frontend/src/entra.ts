import { InteractionRequiredAuthError, PublicClientApplication, type AuthenticationResult, type Configuration, type RedirectRequest } from '@azure/msal-browser'

import type { ConfigResponse, IdentitySession } from './types'

function preferredLoopbackOrigin() {
  if (typeof window === 'undefined') return undefined
  const url = new URL(window.location.href)
  if (url.hostname === '127.0.0.1') {
    url.hostname = 'localhost'
    url.pathname = '/'
    url.search = ''
    url.hash = ''
    return url.toString()
  }
  return `${window.location.origin}/`
}

export class EntraAuthClient {
  private app: PublicClientApplication

  private scopes: string[]

  constructor(config: ConfigResponse['runtime']['identity']['entra']) {
    const redirectUri = preferredLoopbackOrigin()
    const msalConfig: Configuration = {
      auth: {
        clientId: config.client_id,
        authority: config.authority,
        redirectUri,
        postLogoutRedirectUri: redirectUri,
      },
      cache: {
        cacheLocation: 'sessionStorage',
      },
    }
    this.app = new PublicClientApplication(msalConfig)
    this.scopes = [config.scope].filter(Boolean)
  }

  async initialize(): Promise<void> {
    await this.app.initialize()
    await this.app.handleRedirectPromise()
    const active = this.app.getActiveAccount() ?? this.app.getAllAccounts()[0] ?? null
    if (active) {
      this.app.setActiveAccount(active)
    }
  }

  get accountName(): string {
    const account = this.app.getActiveAccount() ?? this.app.getAllAccounts()[0] ?? null
    return account?.name || account?.username || ''
  }

  async signIn(): Promise<void> {
    const request: RedirectRequest = {
      scopes: this.scopes,
      prompt: 'select_account',
    }
    await this.app.loginRedirect(request)
  }

  async signOut(): Promise<void> {
    const account = this.app.getActiveAccount() ?? this.app.getAllAccounts()[0] ?? null
    await this.app.logoutRedirect({ account: account ?? undefined })
  }

  async acquireAccessToken(): Promise<string | null> {
    const account = this.app.getActiveAccount() ?? this.app.getAllAccounts()[0] ?? null
    if (!account) {
      return null
    }
    this.app.setActiveAccount(account)
    let result: AuthenticationResult
    try {
      result = await this.app.acquireTokenSilent({
        account,
        scopes: this.scopes,
      })
    } catch (error) {
      if (error instanceof InteractionRequiredAuthError) {
        await this.app.acquireTokenRedirect({
          account,
          scopes: this.scopes,
        })
        return null
      }
      throw error
    }
    return result.accessToken || null
  }

  mergeIdentity(identity: IdentitySession | null): IdentitySession | null {
    if (!identity) return null
    return {
      ...identity,
      display_name: identity.display_name || this.accountName,
      actor_name: identity.actor_name || identity.display_name || this.accountName || identity.email || '',
    }
  }
}
