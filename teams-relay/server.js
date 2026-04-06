import 'dotenv/config'
import express from 'express'

const app = express()
app.use(express.json())

const port = Number(process.env.PORT || 8787)

app.get('/health', (_request, response) => {
  response.json({ status: 'ok' })
})

// Outbound hook: Expert Agent calls this to ask the relay to send a Teams message.
app.post('/messages', async (request, response) => {
  const { channel_key = '', body = '', recipient = {} } = request.body || {}
  response.json({
    status: 'stub',
    channel_key,
    body,
    recipient,
    message: 'Relay scaffold received the outbound Teams message request.',
  })
})

// Inbound helper: you can use this later to simulate a Teams reply locally.
app.post('/simulate-inbound', async (request, response) => {
  response.json({
    status: 'stub',
    message: 'Inbound simulation endpoint is ready.',
    payload: request.body || {},
  })
})

app.listen(port, () => {
  console.log(`Teams relay listening on http://localhost:${port}`)
})
