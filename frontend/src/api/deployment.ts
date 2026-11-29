// Path deployments share an origin, so their browser data needs a separate namespace.
export const STORAGE_PREFIX = import.meta.env.BASE_URL === "/" ? "" : `ascend:${import.meta.env.BASE_URL}:`;
export const storageKey = (name: string) => STORAGE_PREFIX + name;
