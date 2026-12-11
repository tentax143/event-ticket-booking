import { setupServer } from 'msw/node'

// Mocks the API at the network level: tests add handlers per case with server.use(...).
export const server = setupServer()
