# Marketplace Proxy (HACS Proxy)

Set up an HTTP proxy for the Home Assistant **Marketplace** integration (the built-in
replacement for HACS since Home Assistant 2026.11), so catalog, GitHub API and
download requests all go through your proxy.

为 Home Assistant **Marketplace**（Home Assistant 2026.11 起内置，取代 HACS）提供代理设置，
使目录、GitHub API 和文件下载请求都通过代理访问。

## Compatibility

- Home Assistant 2026.11+ with the built-in `marketplace` integration.
- Legacy HACS 1.x/2.x is still handled if present on older Home Assistant versions,
  but the manifest now depends on `marketplace`.

## Usage

1. Copy `custom_components/hacs_proxy` into your Home Assistant configuration directory.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Marketplace Proxy**.
4. Enter the proxy URL, e.g. `http://192.168.1.10:7890`.
5. The proxy is applied immediately. Changing the options reloads the integration;
   reloading Marketplace re-applies the proxy automatically.

Notes:

- The Marketplace can also use its built-in China relay profile
  (**Marketplace → Configure → Download profile → hasscn**) as an alternative to a proxy.
- The Marketplace's own GitHub device-login flow (first setup / re-auth) creates its
  own HTTP session and is not covered by this proxy.
