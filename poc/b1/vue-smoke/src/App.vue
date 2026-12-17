<script setup lang="ts">
import { computed, ref } from 'vue'
const n=ref<number>(0)
const text=computed<string>(()=>'B1 build smoke: '+n.value)
</script>
<template><main><p>{{text}}</p><button type="button" @click="n++">Test</button></main></template>
